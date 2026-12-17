"""Multi-GPU job launcher (spec §2.7). One job per GPU set; E5-Mistral jobs take a GPU pair (32k: 3).

- Job list generated from the frozen grid (common.py); longest jobs first (LPT).
- GPU reservation: any allowed GPU showing < FREE_MB used by others is claimed one by one with a holder
  process (gpu_hold.py, ~10 GB). Our jobs run on claimed GPUs: the holder shrinks to SMALL_MB while a job
  runs and grows back afterwards, so a claimed GPU is never released between jobs. Claimed GPUs are released
  once no queued work is left (and all at exit; holders also exit if the launcher dies).
- Head-of-line: if the largest waiting job has waited > HOL_WAIT s, smaller jobs stop taking GPUs until it fits.
- Pairs are taken from the same NUMA node / PCIe switch when possible.
- Idempotent: run_job.py skips conditions whose .done.json matches the input hash.
- On CUDA OOM a job is retried (with one more GPU while < 3), up to 4 tries; other failures retried once.
- --deadline HH:MM: no new jobs after it; running ones finish.
Usage: python launch.py [--gpus 0,1,2,3,4,5] [--only mistral_ntk] [--lens 512] [--deadline 08:30] [--dry]
"""
import argparse, os, signal, subprocess, sys, time, json
from common import MODELS, TASKS, ALL_LENS, LOGS, CACHE, conds_for

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
FREE_MB = 1000
BIG_MB, SMALL_MB = 10240, 256      # holder size when idle-but-ours / while our job runs (cards have 11.6 GiB)
HOL_WAIT = 1200


class Holders:
    """One gpu_hold.py process per claimed GPU."""

    def __init__(self):
        self.p, self.dir = {}, f"{LOGS}/hold"
        os.makedirs(self.dir, exist_ok=True)

    def state(self, i):
        try:
            return open(f"{self.dir}/gpu{i}.state").read()
        except OSError:
            return ""

    def claim(self, i):
        try: os.remove(f"{self.dir}/gpu{i}.state")
        except OSError: pass
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(i))
        self.p[i] = subprocess.Popen([PY, f"{HERE}/gpu_hold.py", str(BIG_MB), str(SMALL_MB), str(os.getpid()),
                                      f"{self.dir}/gpu{i}.state"], env=env, stdout=subprocess.DEVNULL,
                                     stderr=open(f"{self.dir}/gpu{i}.err", "a"), preexec_fn=lambda: os.nice(10))
        log(f"claim GPU {i}")

    def alive(self):
        for i, p in list(self.p.items()):
            if p.poll() is not None:
                log(f"holder on GPU {i} exited rc={p.returncode}; GPU unclaimed"); del self.p[i]
        return set(self.p)

    def resize(self, gs, small, timeout=20):
        want = "small" if small else "big"
        for i in gs:
            self.p[i].send_signal(signal.SIGUSR1 if small else signal.SIGUSR2)
        if small:  # wait until memory is actually given back before the job starts
            t = time.time()
            while time.time() - t < timeout and any(self.state(i) != want for i in gs):
                time.sleep(0.5)

    def release(self, i):
        p = self.p.pop(i); p.terminate()
        try: p.wait(10)
        except subprocess.TimeoutExpired: p.kill()
        log(f"release GPU {i}")

    def release_all(self):
        for i in list(self.p):
            self.release(i)


def log(msg):
    print(f"[{time.strftime('%T')}] {msg}", flush=True)
NUMA = [{0, 1, 2}, {3, 4, 5}]          # ugcpu1 topology (nvidia-smi topo -m)
SEC_PER_DOC = {"mistral_ntk": {256: .1, 512: .15, 1024: .3, 2048: .6, 4096: 1.2, 8192: 3.2, 16384: 8.2, 32768: 11.6},
               "small": .03}
# measured on ugcpu1: E5-Mistral 32k OOMs on 2 x 12 GB even with FlashAttention-2; fits on 3 (8.5 GB/GPU, 11.6 s/doc)
GPUS_OVERRIDE = {("mistral_ntk", 32768): 3}


def make_jobs(models, lens):
    jobs = []
    for m in models:
        for task in TASKS:
            for L in lens:
                conds = conds_for(m, L)
                spd = SEC_PER_DOC["mistral_ntk"][L] if m == "mistral_ntk" else SEC_PER_DOC["small"]
                if m == "mistral_ntk" and L >= 4096:
                    groups = [[c] for c in conds]            # split long mistral work per condition
                else:
                    groups = [conds]
                for g in groups:
                    jobs.append(dict(name=f"{m}.{task}.{L}.{'+'.join(g)}", model=m, task=task, len=L,
                                     conds=g, gpus=GPUS_OVERRIDE.get((m, L), MODELS[m]["gpus"]), cost=60 + 100 * len(g) * spd, tries=0))
    return sorted(jobs, key=lambda j: -j["cost"])


def is_done(j):
    return all(os.path.exists(f"{CACHE}/{j['model']}/{j['task']}/{j['len']}/{c}.done.json") for c in j["conds"])


def gpu_used_mb():
    out = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout
    return {int(a): int(b) for a, b in (l.split(",") for l in out.strip().splitlines())}


def pick(free, n):
    for grp in NUMA:
        s = sorted(free & grp)
        if len(s) >= n:
            return s[:n]
    s = sorted(free)
    return s[:n] if len(s) >= n else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpus", default="0,1,2,3,4,5")
    ap.add_argument("--only", default=",".join(MODELS))
    ap.add_argument("--lens", default=",".join(map(str, ALL_LENS)))
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--deadline", default=None,
                    help="HH:MM local time; after it no new jobs start, running ones finish, then exit")
    a = ap.parse_args()
    deadline = None
    if a.deadline:
        hh, mm = map(int, a.deadline.split(":"))
        lt = time.localtime()
        deadline = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
        if deadline <= time.time():
            deadline += 86400
        print("deadline", time.strftime("%F %T", time.localtime(deadline)), flush=True)
    allowed = {int(x) for x in a.gpus.split(",")}
    jobs = [j for j in make_jobs(a.only.split(","), [int(x) for x in a.lens.split(",")]) if not is_done(j)]
    print(f"{len(jobs)} jobs, est {sum(j['cost'] * j['gpus'] for j in jobs) / 3600:.1f} GPU-h", flush=True)
    if a.dry:
        for j in jobs: print(j["name"], j["gpus"], round(j["cost"]))
        return
    os.makedirs(f"{LOGS}/jobs", exist_ok=True)
    tsv = open(f"{LOGS}/launcher.tsv", "a")
    H = Holders()
    try:
        failed, unstarted = loop(jobs, allowed, deadline, tsv, H)
    finally:
        H.release_all()
    print("ALL_DONE failed=", json.dumps(failed), "unstarted=", json.dumps(unstarted), flush=True)


def loop(jobs, allowed, deadline, tsv, H):
    running, failed, unstarted = {}, [], []
    env0 = dict(os.environ, CHUNKING_MODE="no_chunk", HF_HUB_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    last_status, head_wait = 0, None
    while jobs or running:
        for p, (j, g, t0, logf, off) in list(running.items()):
            rc = p.poll()
            if rc is None:
                continue
            del running[p]
            H.resize([i for i in g if i in H.alive()], small=False)   # job done: holder re-grows, GPU stays ours
            dur = time.time() - t0
            tsv.write(f"{time.strftime('%F %T')}\t{j['name']}\tgpus={','.join(map(str, g))}\trc={rc}\t{dur:.0f}s\n"); tsv.flush()
            print(f"[{time.strftime('%T')}] end {j['name']} rc={rc} {dur:.0f}s", flush=True)
            if rc != 0:
                with open(logf) as f:
                    f.seek(off); txt = f.read()            # only this attempt's output
                oom = "out of memory" in txt.lower() or "OutOfMemoryError" in txt
                j["tries"] += 1
                # OOM is often another user's process growing on a shared GPU: retry (with one more GPU
                # while < 3), up to 4 attempts in total; other errors get one retry.
                if j["tries"] < (4 if oom else 2):
                    if oom and j["gpus"] < 3 and MODELS[j["model"]].get("shard"):
                        j["gpus"] += 1
                    j["not_before"] = time.time() + (120 if oom else 0)   # back off before retrying
                    jobs.insert(0, j)
                else:
                    failed.append(j["name"])
        past_deadline = deadline is not None and time.time() >= deadline
        if past_deadline and jobs:
            print(f"[{time.strftime('%T')}] DEADLINE reached: not starting {len(jobs)} jobs: "
                  + json.dumps([j["name"] for j in jobs]), flush=True)
            unstarted = [j["name"] for j in jobs]; jobs = []
        busy = {x for v in running.values() for x in v[1]}
        held = H.alive()
        used = gpu_used_mb()
        if jobs:   # claim every allowed GPU that nobody else is using, one by one as they become free
            for i in sorted(allowed - held):
                if used.get(i, 10**6) < FREE_MB:
                    H.claim(i)
            held = H.alive()
        else:      # nothing left to start: release claimed GPUs that are idle
            for i in sorted(held - busy):
                H.release(i)
            held = H.alive()
        # usable only once its holder is up and has written a state (signals before that would kill it)
        free = {i for i in held - busy if H.state(i) in ("big", "small")}
        if time.time() - last_status > 600:   # status line every 10 min, so the morning log shows any blocking
            others = {i: mb for i, mb in used.items() if i in allowed and i not in held}
            log(f"status: running={len(running)} queued={len(jobs)} failed={len(failed)} "
                f"claimed={sorted(held)} | not ours (MB used)={others}")
            last_status = time.time()
        ready = [j for j in jobs if j.get("not_before", 0) <= time.time()]
        if ready and pick(free, ready[0]["gpus"]) is None:
            head_wait = head_wait or time.time()
            if time.time() - head_wait > HOL_WAIT:   # stop smaller jobs from starving the largest one
                ready = ready[:1]
        else:
            head_wait = None
        for j in ready:
            g = pick(free, j["gpus"])
            if g is None:
                continue
            jobs.remove(j); free -= set(g)
            H.resize(g, small=True)
            logf = f"{LOGS}/jobs/{j['name']}.log"
            env = dict(env0, CUDA_VISIBLE_DEVICES=",".join(map(str, g)))
            cmd = [PY, f"{HERE}/run_job.py", "--model", j["model"], "--task", j["task"],
                   "--len", str(j["len"]), "--conds", ",".join(j["conds"])]
            off = os.path.getsize(logf) if os.path.exists(logf) else 0
            p = subprocess.Popen(cmd, env=env, stdout=open(logf, "a"), stderr=subprocess.STDOUT,
                                 preexec_fn=lambda: os.nice(10))
            running[p] = (j, g, time.time(), logf, off)
            log(f"start {j['name']} on GPU {g} (try {j['tries'] + 1})")
        time.sleep(10)
    return failed, unstarted


if __name__ == "__main__":
    main()
