"""GPU reservation holder: keeps one GPU claimed for our run (spec §2.7, reservation).

Holds BIG MiB while the GPU is idle-but-ours, shrinks to SMALL MiB while one of our jobs runs on it,
so the GPU is never unclaimed between jobs. Controlled by the launcher:
  SIGUSR1 -> shrink to SMALL   SIGUSR2 -> grow to BIG   (state written to STATE file: "small"/"big")
Exits by itself if the launcher (parent) dies, so a crash never leaves the GPU locked.
Usage (CUDA_VISIBLE_DEVICES=<one gpu>): python gpu_hold.py BIG_MB SMALL_MB PARENT_PID STATE_FILE
"""
import os, signal, sys, time

big, small, ppid, state = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
want = {"v": big}
# handlers BEFORE importing torch: a signal during the (slow) import must not hit the default action (terminate)
signal.signal(signal.SIGUSR1, lambda *_: want.__setitem__("v", small))
signal.signal(signal.SIGUSR2, lambda *_: want.__setitem__("v", big))
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
import torch  # noqa: E402

buf, cur = None, None
while True:
    if os.getppid() != ppid:          # launcher gone -> release
        sys.exit(0)
    if want["v"] != cur:
        target = want["v"]
        try:
            buf = None
            torch.cuda.empty_cache()
            buf = torch.empty(target * 2**20, dtype=torch.uint8, device="cuda")
            cur = target
            tmp = state + ".tmp"
            open(tmp, "w").write("small" if target == small else "big")
            os.replace(tmp, state)
        except torch.cuda.OutOfMemoryError:
            buf = None                 # e.g. job still releasing memory: keep a minimal claim, retry soon
            torch.cuda.empty_cache()
            buf = torch.empty(small * 2**20, dtype=torch.uint8, device="cuda")
            cur = small
    time.sleep(0.5)
