"""P0 diagnosis from cached embeddings only (CPU, numpy). Run on ugcpu1 with system python3 -I.
Checks:
 A. embedding norms per condition (unnormalised dot products would bias argmax)
 B. query embeddings identical across conditions
 C. doc order in built/*.jsonl identical across conditions (metrics.py assumes it)
 D. gold-moved recompute reproduces results/goldmoved numbers; gold margin per condition
 E. haystack integrity: removing the target from P0 text gives the Random haystack
 F. natural-position control: in the untouched Random condition, Acc@1 by where the
    released generator happened to put the target (no re-insertion involved)
 G. eye-check: start of a few P0 gold documents
"""
import glob, json, os, re, sys
import numpy as np

ROOT = "/localdata/ywjong/longembed"
CACHE, BUILT = ROOT + "/cache", ROOT + "/data/built"
PK = ["P0", "P25", "P50", "P75", "P100"]


def rj(p):
    with open(p) as f:
        return [json.loads(l) for l in f]


def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


out = {"norms": [], "query_same": [], "order_same": [], "gm": [], "hay": [], "natural": []}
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
    frac0 = {r["doc_id"]: r["frac"] for r in b0}
    out["norms"].append((m, t, L, "Random", float(np.linalg.norm(D0, axis=1).min()), float(np.linalg.norm(D0, axis=1).max()),
                         float(np.linalg.norm(Q0, axis=1).min()), float(np.linalg.norm(Q0, axis=1).max())))
    # F: natural position in untouched Random docs
    for r in res0:
        out["natural"].append((m, t, L, frac0[r["gold"]], r["correct"]))
    for c in PK:
        if not os.path.exists("%s/%s.done.json" % (d, c)):
            continue
        Dc = np.load("%s/%s.docs.npy" % (d, c)).astype(np.float64)
        Qc = np.load("%s/%s.queries.npy" % (d, c)).astype(np.float64)
        bc = rj("%s/%s/%s/%d/%s.jsonl" % (BUILT, m, t, L, c))
        out["norms"].append((m, t, L, c, float(np.linalg.norm(Dc, axis=1).min()), float(np.linalg.norm(Dc, axis=1).max()),
                             float(np.linalg.norm(Qc, axis=1).min()), float(np.linalg.norm(Qc, axis=1).max())))
        out["query_same"].append((m, t, L, c, float(np.abs(Qc - Q0).max())))
        out["order_same"].append((m, t, L, c, [r["doc_id"] for r in bc] == dids))
        # D: gold-moved recompute + margins
        corr, margins, ranks = [], [], []
        for qi, r in enumerate(res0):
            g = dids.index(r["gold"])
            s = Q0[qi] @ D0.T
            s[g] = Q0[qi] @ Dc[g]
            others = np.delete(s, g)
            corr.append(int(np.argmax(s) == g))
            margins.append(float(s[g] - others.max()))
            ranks.append(int((others > s[g]).sum()) + 1)
        out["gm"].append((m, t, L, c, 100 * np.mean(corr), float(np.median(margins)), float(np.mean(ranks))))
        # E: haystack integrity (each doc: target removed from P-text == target removed from Random text)
        bad = 0
        for r0, rc in zip(b0, bc):
            p0 = r0["text"].split("\n")
            pc = rc["text"].split("\n")
            if len(p0) != 3 or len(pc) != 3:
                bad += 1
                continue
            if p0[1] != pc[1]:
                bad += 1
                continue
            h0 = norm_ws(p0[0] + " " + p0[2])
            hc = norm_ws(pc[0] + " " + pc[2])
            if rc.get("trunc_tok", 0) == 0 and h0 != hc:
                bad += 1
        out["hay"].append((m, t, L, c, bad))

print("== A. norms (doc min/max, query min/max)")
for x in out["norms"]:
    if x[3] in ("Random", "P0", "P100"):
        print("%-11s %-7s %5d %-6s doc %.4f-%.4f  q %.4f-%.4f" % x)
print("\n== B. max |Q_c - Q_Random| (should be ~0)")
print(max(x[4] for x in out["query_same"]), "over", len(out["query_same"]), "conditions")
print("\n== C. doc order identical across conditions:", all(x[4] for x in out["order_same"]))
print("\n== E. docs whose haystack/target differ from Random (excl. truncated):",
      sum(x[4] for x in out["hay"]), "over", len(out["hay"]), "conditions")
for x in out["hay"]:
    if x[4]:
        print("   ", x)
print("\n== D. gold-moved Acc@1, median gold margin (gold score - best distractor), mean gold rank")
for x in out["gm"]:
    if x[2] != 512:
        print("%-11s %-7s %5d %-5s acc %5.1f  margin %+.4f  rank %.2f" % x)

print("\n== F. natural-position control: untouched Random docs, Acc@1 by released target position")
bins = [(0, .1), (.1, .4), (.4, .6), (.6, .9), (.9, 1.01)]
nat = {}
for m, t, L, f, c in out["natural"]:
    if L > 4096 and m != "mistral_ntk":
        continue  # 4k models truncate >4k docs, target often lost
    if m == "mistral_ntk" and L > 16384:
        continue
    for lo, hi in bins:
        if lo <= f < hi:
            nat.setdefault((m, t, (lo, hi)), []).append(c)
print("%-11s %-7s " % ("model", "task") + " ".join("%11s" % ("[%.1f,%.1f)" % b) for b in bins))
for m in ["e5base4k", "e5rope_se", "mistral_ntk"]:
    for t in ["passkey", "needle"]:
        cells = []
        for b in bins:
            v = nat.get((m, t, b), [])
            cells.append("%5.1f (n=%2d)" % (100 * np.mean(v), len(v)) if v else "    -      ")
        print("%-11s %-7s " % (m, t) + " ".join(cells))

print("\n== G. eye-check: P0 gold docs (first 220 chars) for 2 queries per task, mistral_ntk 4096")
for t in ["passkey", "needle"]:
    b = rj("%s/mistral_ntk/%s/4096/P0.jsonl" % (BUILT, t))
    br = rj("%s/mistral_ntk/%s/4096/Random.jsonl" % (BUILT, t))
    for r, r0 in list(zip(b, br))[:2]:
        print("--", t, r["doc_id"], "start_tok", r.get("start_tok"), "frac", r.get("frac"), "| Random frac", r0.get("frac"))
        print("   P0    :", repr(r["text"][:220]))
        i = r0["text"].find("\n")
        print("   Random:", repr(r0["text"][max(0, i - 60):i + 160]))
