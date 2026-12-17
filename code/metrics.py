"""Pre-registered metrics (spec §2.5) from cached per-query results. CPU only.

Outputs (ROOT/results/): acc_table.csv, random_gate.csv, position_metrics.csv, h2.csv, summary.md
Dev length (512) position conditions are excluded from analysis.
"""
import csv, glob, json, os, itertools
import numpy as np
from scipy.stats import binomtest
from common import ROOT, CACHE, BUILT, MODELS, TASKS, ALL_LENS, POS, DEV_LEN, PAPER_AVG, read_jsonl

B = 10_000
RNG = np.random.default_rng(4221)
PK = list(POS)  # P0..P100
OUT = f"{ROOT}/results"


def load_allmoved():
    """Design B: all 100 docs rebuilt at position p (scored inside run_job.py)."""
    R = {}
    for f in glob.glob(f"{CACHE}/*/*/*/*.results.jsonl"):
        m, t, L, name = f.split("/")[-4:]
        c = name.split(".")[0]
        R[(m, t, int(L), c)] = {r["qid"]: r["correct"] for r in read_jsonl(f)}
    return R


def load_goldmoved():
    """Design A (primary, TA: distractors unchanged): for each query only its gold doc is moved to p;
    the other 99 docs keep their released (Random) text/embeddings."""
    R = {}
    for f in glob.glob(f"{CACHE}/*/*/*/Random.results.jsonl"):
        d = os.path.dirname(f)
        m, t, L = d.split("/")[-3:]
        D0 = np.load(f"{d}/Random.docs.npy")
        res0 = read_jsonl(f)
        R[(m, t, int(L), "Random")] = {r["qid"]: r["correct"] for r in res0}
        built = f"{BUILT}/{m}/{t}/{L}"
        dids = [r["doc_id"] for r in read_jsonl(f"{built}/Random.jsonl")]
        for c in PK:
            if not os.path.exists(f"{d}/{c}.done.json"):
                continue
            Dc, Q = np.load(f"{d}/{c}.docs.npy"), np.load(f"{d}/{c}.queries.npy")
            assert [r["doc_id"] for r in read_jsonl(f"{built}/{c}.jsonl")] == dids
            out = {}
            for qi, r in enumerate(res0):
                g = dids.index(r["gold"])
                s = Q[qi] @ D0.T
                s[g] = Q[qi] @ Dc[g]
                out[r["qid"]] = int(np.argmax(s) == g)
            R[(m, t, int(L), c)] = out
    return R


def matrix(R, m, t, L):
    """Q x 5 correctness matrix (queries aligned) for the position conditions, or None."""
    if not all((m, t, L, c) in R for c in PK):
        return None
    qids = sorted(R[(m, t, L, "P0")])
    return np.array([[R[(m, t, L, c)][q] for c in PK] for q in qids], dtype=float)


def stats(A):
    """A: (..., 5) accuracies -> dict of statistics (vectorised over leading dims)."""
    edge = (A[..., 0] + A[..., 4]) / 2
    mid = A[..., 1:4].mean(-1)
    return dict(MEG=edge - mid, Primacy=A[..., 0] - A[..., 2], Recency=A[..., 4] - A[..., 2],
                PV=A.std(-1), Range=A.max(-1) - A.min(-1))


def boot(M):
    idx = RNG.integers(0, len(M), size=(B, len(M)))
    return M[idx].mean(1)  # B x 5, all positions of a query resampled together


def ci(x):
    return float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))


def pv_noise_floor(M, n=2000):
    """PV when position labels are permuted within each query (no true position effect)."""
    out = np.empty(n)
    for i in range(n):
        P = np.array([RNG.permutation(r) for r in M])
        out[i] = P.mean(0).std()
    return float(np.mean(out)), float(np.percentile(out, 95))


def holm(ps):
    order = np.argsort(ps); adj = np.empty(len(ps)); run = 0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - k) * ps[i])); adj[i] = run
    return adj


def main():
    for design, loader in [("goldmoved", load_goldmoved), ("allmoved", load_allmoved)]:
        global OUT
        OUT = f"{ROOT}/results/{design}"
        print(f"\n######## design: {design} ########")
        run(loader())


def run(R):
    os.makedirs(OUT, exist_ok=True)
    # 1) accuracy table
    with open(f"{OUT}/acc_table.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "task", "len", "cond", "acc1", "n"])
        for k in sorted(R):
            v = list(R[k].values()); w.writerow([*k, round(100 * np.mean(v), 1), len(v)])
    # 2) Random reproduction gate
    gate = []
    for m in MODELS:
        for t in TASKS:
            accs = [100 * np.mean(list(R[(m, t, L, "Random")].values())) for L in ALL_LENS if (m, t, L, "Random") in R]
            if len(accs) == len(ALL_LENS):
                avg = float(np.mean(accs)); paper = PAPER_AVG[(m, t)]
                gate.append(dict(model=m, task=t, ours=round(avg, 1), paper=paper, diff=round(avg - paper, 1),
                                 pass_2pt=abs(avg - paper) <= 2, per_len=[round(a, 1) for a in accs]))
    with open(f"{OUT}/random_gate.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["model", "task", "ours", "paper", "diff", "pass_2pt", "per_len"])
        w.writeheader(); [w.writerow(g) for g in gate]
    # 3) position metrics (+ uncertainty), excluding dev length
    rows, boots = [], {}
    for m in MODELS:
        for t in TASKS:
            for L in MODELS[m]["pos_lens"]:
                M = matrix(R, m, t, L)
                if M is None:
                    continue
                A = M.mean(0); bA = boot(M); boots[(m, t, L)] = bA
                s, bs = stats(A), stats(bA)
                p_meg = float(min(1.0, 2 * min((bs["MEG"] <= 0).mean(), (bs["MEG"] >= 0).mean())))
                n01 = int(((M[:, 0] == 1) & (M[:, 2] == 0)).sum()); n10 = int(((M[:, 0] == 0) & (M[:, 2] == 1)).sum())
                mcn = binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
                nf_mean, nf_95 = pv_noise_floor(M)
                r = dict(model=m, task=t, len=L, n=len(M))
                for i, c in enumerate(PK):
                    r[f"A_{c}"] = round(100 * A[i], 1); lo, hi = ci(bA[:, i]); r[f"A_{c}_ci"] = f"[{100*lo:.1f},{100*hi:.1f}]"
                for k in ["MEG", "Primacy", "Recency", "PV", "Range"]:
                    lo, hi = ci(bs[k]); r[k] = round(100 * float(s[k]), 1); r[f"{k}_ci"] = f"[{100*lo:.1f},{100*hi:.1f}]"
                r["MEG_p_boot"] = round(p_meg, 4); r["McNemar_P0_vs_P50_p"] = round(float(mcn), 4)
                r["PV_noise_mean"], r["PV_noise_95"] = round(100 * nf_mean, 1), round(100 * nf_95, 1)
                for i, c in enumerate(PK):
                    r[f"absdrop_{c}"] = round(100 * (A[i] - A[0]), 1)
                    r[f"RRS_{c}"] = round(A[i] / A[0], 3) if A[0] >= 0.10 else "n/a"
                rows.append(r)
    if rows:
        adj = holm(np.array([r["MEG_p_boot"] for r in rows]))
        for r, p in zip(rows, adj):
            r["MEG_p_holm"] = round(float(p), 4)
            r["H1_supported"] = r["MEG"] > 0 and r["MEG_p_holm"] < 0.05
            r["U_shape"] = r["H1_supported"] and r["Primacy"] > 0 and r["Recency"] > 0
        with open(f"{OUT}/position_metrics.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); [w.writerow(r) for r in rows]
    # 4) H2: within-model length trend, independent bootstrap per length
    h2 = []
    for m in MODELS:
        for t in TASKS:
            Ls = [L for L in MODELS[m]["pos_lens"] if (m, t, L) in boots]
            for L1, L2 in itertools.combinations(Ls, 2):
                b1, b2 = stats(boots[(m, t, L1)]), stats(boots[(m, t, L2)])
                for k in ["PV", "MEG"]:
                    d = b2[k] - b1[k]; lo, hi = ci(d)
                    h2.append(dict(model=m, task=t, short=L1, long=L2, stat=k, delta=round(100 * float(np.mean(d)), 1),
                                   ci=f"[{100*lo:.1f},{100*hi:.1f}]", excludes_0=bool(lo > 0 or hi < 0)))
    if h2:
        with open(f"{OUT}/h2.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(h2[0])); w.writeheader(); [w.writerow(r) for r in h2]
    # 5) markdown summary
    with open(f"{OUT}/summary.md", "w") as f:
        f.write("# Results summary (auto-generated)\n\n## Random reproduction gate (avg over 8 lengths, Acc@1 %)\n\n")
        f.write("| model | task | ours | paper | diff | pass ±2 |\n|---|---|---|---|---|---|\n")
        for g in gate:
            f.write(f"| {g['model']} | {g['task']} | {g['ours']} | {g['paper']} | {g['diff']} | {g['pass_2pt']} |\n")
        f.write("\n## Position curves (Acc@1 %, test lengths)\n\n| model | task | len | P0 | P25 | P50 | P75 | P100 | MEG [95% CI] | Holm p | PV (noise 95%) | U-shape |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write(f"| {r['model']} | {r['task']} | {r['len']} | " + " | ".join(str(r[f'A_{c}']) for c in PK) +
                    f" | {r['MEG']} {r['MEG_ci']} | {r['MEG_p_holm']} | {r['PV']} ({r['PV_noise_95']}) | {r['U_shape']} |\n")
    print(open(f"{OUT}/summary.md").read())


if __name__ == "__main__":
    main()
