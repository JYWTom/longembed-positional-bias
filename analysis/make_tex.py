"""Write LaTeX appendix tables for report/ from analysis/bundle.json (+ bundle_fine.json if present),
and copy figures into report/figures. Run after make_figures.py (and make_fine.py for the fine grid)."""
import json, os, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REP = f"{ROOT}/report"
os.makedirs(f"{REP}/tables", exist_ok=True); os.makedirs(f"{REP}/figures", exist_ok=True)
for f in os.listdir(f"{HERE}/figures"):
    if f.endswith(".pdf"):
        shutil.copy(f"{HERE}/figures/{f}", f"{REP}/figures/{f}")
shutil.copy(f"{HERE}/tables/main_results.tex", f"{REP}/tables/main_results.tex")
B = json.load(open(f"{HERE}/bundle.json"))
NAMES = {"e5base4k": "E5-Base", "e5rope_se": "E5-RoPE", "mistral_ntk": "E5-Mistral"}
P = {"P0": 0, "P25": .25, "P50": .5, "P75": .75, "P100": 1}


def esc(s):
    return (s.replace("\\", "\\textbackslash{}").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_")
             .replace("#", "\\#").replace("$", "\\$").replace("π", "$\\pi$").replace("²", "$^2$").replace("…", "\\ldots{}")
             .replace("“", "``").replace("”", "''").replace('"', "''"))


# retention
ret = B["retention"]
with open(f"{REP}/tables/retention_tex.tex", "w") as f:
    f.write("Every position-controlled input was re-tokenized exactly as the encoder sees it. Table~\\ref{tab:ret} gives, per model, "
            "the inputs checked at the analysed lengths, how many kept the whole target inside the model window, the largest "
            "number of haystack tokens removed to fit, and the largest distance between the realised and requested position. "
            "For the released (Random) documents, the 4k models keep the target in only 44--55 (8k), 26--27 (16k) and 9--10 (32k) "
            "of 100 documents because the encoder truncates long inputs; E5-Mistral keeps all.\n\n")
    f.write("\\begin{table}[h]\n\\centering\\small\n\\begin{tabular}{lrrrr}\n\\toprule\nModel & inputs & retained & trunc.\\ tok. & max $|f-p|$ \\\\\n\\midrule\n")
    for m in NAMES:
        rs = [r for r in ret if r["model"] == m and r["cond"] != "Random" and r["len"] != 512]
        err = max(max(abs(r["frac_min"] - P[r["cond"]]), abs(r["frac_max"] - P[r["cond"]])) for r in rs)
        f.write(f"{NAMES[m]} & {sum(r['docs'] for r in rs)} & {sum(r['retained'] for r in rs)} & "
                f"{max(r['trunc_tok_max'] for r in rs)} & {err:.4f} \\\\\n")
    f.write("\\bottomrule\n\\end{tabular}\n\\caption{Retention check of the position-controlled inputs (1k--4k; E5-Mistral also 8k, 16k).}\n\\label{tab:ret}\n\\end{table}\n")

# runtime (analysed lengths + 32k)
agg = {}
for d in B["done"]:
    agg.setdefault((d["model"], d["len"]), []).append(d)
with open(f"{REP}/tables/runtime_tex.tex", "w") as f:
    f.write("Median wall time to embed one condition (100 documents and 50 queries) on RTX 3080 Ti (12 GB) cards in fp16, "
            "excluding model loading, and the peak memory per card. E5-Mistral is sharded over 2 cards (3 at 32k).\n\n")
    f.write("\\begin{table}[h]\n\\centering\\small\n\\begin{tabular}{lrrrr}\n\\toprule\nModel & len & s/cond. & GB/card & cards \\\\\n\\midrule\n")
    for m in NAMES:
        for L in [1024, 4096, 16384, 32768]:
            ds = agg.get((m, L))
            if not ds:
                continue
            sec = np.median([x["seconds"] for x in ds]); pk = max(max(x["peak_gb"] or [0]) for x in ds)
            f.write(f"{NAMES[m]} & {L // 1024}k & {sec:.1f} & {pk:.1f} & {len(str(ds[0]['gpus']).split(','))} \\\\\n")
    tot = sum(x["seconds"] or 0 for x in B["done"]) / 3600
    f.write(f"\\bottomrule\n\\end{{tabular}}\n\\caption{{Runtime. All {len(B['done'])} conditions: {tot:.1f} h of embedding time.}}\n\\end{{table}}\n")

# failures
cells = {(c["model"], c["task"], c["len"], c["cond"]): c["rows"] for c in B["cells"]}
with open(f"{REP}/tables/failures_tex.tex", "w") as f:
    f.write("Gold-moved failures: the gold target placed at position $p$ loses to a distractor; we show the distractor's own "
            "target sentence and cosine scores, and the same gold document's result at P0.\n\\begin{itemize}\\small\n")
    for (m, t, L, c) in [("mistral_ntk", "needle", 16384, "P75"), ("e5rope_se", "needle", 2048, "P100"),
                         ("e5base4k", "passkey", 2048, "P100")]:
        rows = [r for r in cells[(m, t, L, c)] if not r["gm_correct"]]
        p0 = {r["qid"]: r for r in cells[(m, t, L, "P0")]}
        for r in rows[1:2]:
            q = esc(B["queries"][t + "/" + r["qid"]]); g = esc(B["targets"][t + "/" + r["gold"]]); o = esc(B["targets"][t + "/" + r["gm_best_other"]])
            f.write(f"\\item \\textbf{{{NAMES[m]}, {t}, {L // 1024}k, {c}}} ({len(rows)}/50 fail). Q: \\textit{{{q}}} "
                    f"Gold (rank {r['gm_rank']}, {r['gm_gold_score']:.3f}): ``{g}'' Top-1 ({r['gm_best_other_score']:.3f}): ``{o}'' "
                    f"At P0: rank {p0[r['qid']]['gm_rank']} ({p0[r['qid']]['gm_gold_score']:.3f}).\n")
    f.write("\\end{itemize}\n")

# fine grid
fine = f"{HERE}/tables/fine_tex.tex"
if os.path.exists(fine):
    shutil.copy(fine, f"{REP}/tables/fine_tex.tex")
else:
    with open(f"{REP}/tables/fine_tex.tex", "w") as f:
        f.write("\\todo{fine-grained sweep results pending}\n")
print("ok", sorted(os.listdir(f"{REP}/tables")))
