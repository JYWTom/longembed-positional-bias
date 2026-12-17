"""Export a compact analysis bundle from the ugcpu1 cache (CPU, numpy only) as JSON on stdout.
Per (model, task, len, cond): per-query all-moved results, per-query gold-moved results with
gold score / best distractor, gold doc position metadata. Plus targets, queries, retention, runtime."""
import glob, json, os, sys
import numpy as np

ROOT = "/localdata/ywjong/longembed"
CACHE = os.environ.get("LE_CACHE", ROOT + "/cache")
BUILT = os.environ.get("LE_BUILT", ROOT + "/data/built")
DATA = ROOT + "/data/LongEmbed"
PK = ["P0", "P2", "P5", "P10", "P25", "P50", "P75", "P90", "P95", "P98", "P100"]  # conditions missing from a cache dir are skipped


def rj(p):
    with open(p) as f:
        return [json.loads(l) for l in f]


B = {"cells": [], "targets": {}, "queries": {}, "done": [], "retention": []}
for t in ["passkey", "needle"]:
    for r in rj("%s/%s/queries.jsonl" % (DATA, t)):
        B["queries"][t + "/" + r["qid"]] = r["text"]  # ids repeat across tasks

for d in sorted(glob.glob(CACHE + "/*/*/*")):
    m, t, L = d.split("/")[-3:]
    L = int(L)
    if not os.path.exists(d + "/Random.done.json"):
        continue
    D0 = np.load(d + "/Random.docs.npy").astype(np.float64)
    Q0 = np.load(d + "/Random.queries.npy").astype(np.float64)
    res0 = rj(d + "/Random.results.jsonl")
    b0 = rj("%s/%s/%s/%d/Random.jsonl" % (BUILT, m, t, L))
    dids = [r["doc_id"] for r in b0]
    for r in b0:
        k = t + "/" + r["doc_id"]  # doc ids repeat across tasks
        if k not in B["targets"]:
            parts = r["text"].split("\n")
            B["targets"][k] = parts[1] if len(parts) == 3 else None
    for c in ["Random"] + PK:
        if not os.path.exists("%s/%s.done.json" % (d, c)):
            continue
        dj = json.load(open("%s/%s.done.json" % (d, c)))
        B["done"].append(dict(model=m, task=t, len=L, cond=c, seconds=dj.get("seconds"), load_seconds=dj.get("load_seconds"),
                              gpus=dj.get("gpus"), peak_gb=dj.get("peak_gb"), acc1=dj.get("acc1")))
        Dc = np.load("%s/%s.docs.npy" % (d, c)).astype(np.float64)
        bc = {r["doc_id"]: r for r in rj("%s/%s/%s/%d/%s.jsonl" % (BUILT, m, t, L, c))}
        resc = {r["qid"]: r for r in rj("%s/%s.results.jsonl" % (d, c))}
        rows = []
        for qi, r in enumerate(res0):
            g = dids.index(r["gold"])
            s = Q0[qi] @ D0.T
            s[g] = Q0[qi] @ Dc[g]
            others = s.copy(); others[g] = -9
            j = int(np.argmax(others))
            meta = bc[r["gold"]]
            rows.append(dict(qid=r["qid"], gold=r["gold"],
                             gm_correct=int(s[g] > others[j]), gm_rank=int((others > s[g]).sum()) + 1,
                             gm_gold_score=round(float(s[g]), 5), gm_best_other=dids[j], gm_best_other_score=round(float(others[j]), 5),
                             am_correct=resc[r["qid"]]["correct"], am_top1=resc[r["qid"]]["top1"],
                             frac=meta.get("frac"), start_tok=meta.get("start_tok"), n_tok=meta.get("n_tok"),
                             trunc_tok=meta.get("trunc_tok"), retained=meta.get("retained")))
        B["cells"].append(dict(model=m, task=t, len=L, cond=c, rows=rows))

ret = glob.glob(BUILT + "/retention_*.jsonl")
if ret:
    B["retention"] = rj(ret[0])
json.dump(B, sys.stdout)
