"""Report figures/tables from results/*.csv and analysis/bundle.json (exported from the ugcpu1 cache).
Outputs analysis/figures/*.pdf|png and analysis/tables/*.md|tex. Run with a python that has numpy+matplotlib."""
import csv, json, os, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG, TAB = f"{HERE}/figures", f"{HERE}/tables"
os.makedirs(FIG, exist_ok=True); os.makedirs(TAB, exist_ok=True)
B = json.load(open(f"{HERE}/bundle.json"))
PK = ["P0", "P25", "P50", "P75", "P100"]
NAMES = {"e5base4k": "E5-Base + Tuning (4k)", "e5rope_se": "E5-RoPE + SelfExtend (4k)", "mistral_ntk": "E5-Mistral + NTK (32k)"}
COL = {1024: "#56B4E9", 2048: "#009E73", 4096: "#E69F00", 8192: "#D55E00", 16384: "#CC79A7"}  # Okabe-Ito
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})


def rcsv(p):
    return list(csv.DictReader(open(p)))


def ci(s):
    a, b = re.findall(r"-?[\d.]+", s)
    return float(a), float(b)


PM = {d: rcsv(f"{ROOT}/results/{d}/position_metrics.csv") for d in ["goldmoved", "allmoved"]}
cells = {(c["model"], c["task"], c["len"], c["cond"]): c["rows"] for c in B["cells"]}


def mean_frac(m, t, L, c):
    return float(np.mean([r["frac"] for r in cells[(m, t, L, c)]]))


# ---- Fig 1: position curves (gold-moved), rows = task, cols = model
fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.0), sharey=True)
for i, t in enumerate(["needle", "passkey"]):
    for j, m in enumerate(NAMES):
        ax = axes[i, j]
        for r in PM["goldmoved"]:
            if r["model"] != m or r["task"] != t:
                continue
            L = int(r["len"])
            x = [100 * mean_frac(m, t, L, c) for c in PK]
            y = [float(r[f"A_{c}"]) for c in PK]
            lo = [y[k] - ci(r[f"A_{c}_ci"])[0] for k, c in enumerate(PK)]
            hi = [ci(r[f"A_{c}_ci"])[1] - y[k] for k, c in enumerate(PK)]
            ax.errorbar(x, y, yerr=[lo, hi], color=COL[L], marker="o", ms=3, lw=1.3, capsize=2, label=f"{L // 1024}k")
        ax.set_ylim(-3, 103); ax.set_xticks([0, 25, 50, 75, 100]); ax.grid(axis="y", lw=0.3, alpha=0.5)
        if i == 0:
            ax.set_title(NAMES[m], fontsize=9)
        if j == 0:
            ax.set_ylabel(f"{t.capitalize()}  Acc@1 (%)")
        if i == 1:
            ax.set_xlabel("target start (% of model tokens)")
        if i == 1 and j == 2:
            ax.legend(fontsize=7, frameon=False, title="length", title_fontsize=7, loc="lower left", ncol=3)
fig.tight_layout()
for ext in ["pdf", "png"]:
    fig.savefig(f"{FIG}/fig_position_curves.{ext}", dpi=200)
plt.close(fig)

# ---- Fig 2: MEG / Primacy / Recency vs length, needle, gold-moved
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), sharey=True)
for j, (stat, lab) in enumerate([("MEG", "Middle-vs-Edge Gap"), ("Primacy", "Primacy (P0−P50)"), ("Recency", "Recency (P100−P50)")]):
    ax = axes[j]
    for k, m in enumerate(NAMES):
        rows = [r for r in PM["goldmoved"] if r["model"] == m and r["task"] == "needle"]
        Ls = [int(r["len"]) for r in rows]
        y = np.array([float(r[stat]) for r in rows])
        c = np.array([ci(r[f"{stat}_ci"]) for r in rows])
        xs = np.log2(Ls) + (k - 1) * 0.08
        ax.errorbar(xs, y, yerr=[y - c[:, 0], c[:, 1] - y], marker="os^"[k], ms=4, lw=1.2, capsize=2,
                    color=["#0072B2", "#009E73", "#D55E00"][k], label=NAMES[m])
    ax.axhline(0, color="k", lw=0.5); ax.set_title(lab, fontsize=9)
    ax.set_xticks(np.log2([1024, 2048, 4096, 8192, 16384])); ax.set_xticklabels(["1k", "2k", "4k", "8k", "16k"])
    ax.set_xlabel("document length")
axes[0].set_ylabel("Acc@1 points (needle)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.5, frameon=False)
fig.tight_layout(rect=(0, 0.1, 1, 1))
for ext in ["pdf", "png"]:
    fig.savefig(f"{FIG}/fig_meg_vs_length.{ext}", dpi=200)
plt.close(fig)

# ---- Fig 3 + table: natural-position control (untouched released docs, Random condition)
bins = [(0, .1), (.1, .4), (.4, .6), (.6, .9), (.9, 1.01)]
blab = ["0–10", "10–40", "40–60", "60–90", "90–100"]
nat = {}
for (m, t, L, c), rows in cells.items():
    if c != "Random" or L == 256:
        continue
    if (m != "mistral_ntk" and L > 4096) or L > 16384:
        continue  # 4k models cannot see the target in longer docs; Mistral 32k not position-built
    for r in rows:
        for b in bins:
            if b[0] <= r["frac"] < b[1]:
                nat.setdefault((m, t, b), []).append(r["am_correct"])
fig, axes = plt.subplots(2, 1, figsize=(3.3, 3.9), sharex=True)
with open(f"{TAB}/natural_position_control.md", "w") as f:
    f.write("Acc@1 (%) on the untouched released documents (Random condition), binned by where the dataset put the target "
            "(% of model tokens). Lengths 512–4k (110M models) and 512–16k (E5-Mistral). n in parentheses.\n\n")
    f.write("| model | task | " + " | ".join(blab) + " |\n|---|---|" + "---|" * len(bins) + "\n")
    for i, t in enumerate(["needle", "passkey"]):
        for k, m in enumerate(NAMES):
            v = [nat.get((m, t, b), []) for b in bins]
            acc = [100 * np.mean(x) if x else np.nan for x in v]
            n = np.array([len(x) for x in v])
            se = [100 * np.sqrt(a / 100 * (1 - a / 100) / max(nn, 1)) for a, nn in zip(acc, n)]
            axes[i].errorbar(np.arange(5) + (k - 1) * 0.1, acc, yerr=se, marker="os^"[k], ms=4, lw=1.2, capsize=2,
                             color=["#0072B2", "#009E73", "#D55E00"][k], label=NAMES[m])
            f.write(f"| {NAMES[m]} | {t} | " + " | ".join(f"{a:.1f} ({nn})" for a, nn in zip(acc, n)) + " |\n")
        axes[i].set_title(f"{t.capitalize()} (released docs, no re-insertion)", fontsize=8.5)
        axes[i].set_xticks(range(5)); axes[i].set_xticklabels(blab); axes[i].set_ylabel("Acc@1 (%)")
        axes[i].set_ylim(30, 103); axes[i].grid(axis="y", lw=0.3, alpha=0.5)
axes[1].set_xlabel("released target position (% of model tokens)")
axes[1].legend(fontsize=6.5, frameon=False, loc="lower left")  # passkey panel is empty below 80%
fig.tight_layout()
for ext in ["pdf", "png"]:
    fig.savefig(f"{FIG}/fig_natural_position.{ext}", dpi=200)
plt.close(fig)

# ---- Table: main gold-moved results (LaTeX + md)
def fmt_row(r):
    return [NAMES[r["model"]].split(" (")[0], r["task"], f"{int(r['len']) // 1024}k"] + [r[f"A_{c}"].replace(".0", "") for c in PK] + \
           [f"{float(r['MEG']):.1f} {r['MEG_ci']}", f"{float(r['MEG_p_holm']):.3f}", f"{float(r['PV']):.1f} ({r['PV_noise_95']})"]


hdr = ["Model", "Task", "Len", "P0", "P25", "P50", "P75", "P100", "MEG [95% CI]", "Holm p", "PV (noise95)"]
with open(f"{TAB}/main_results.md", "w") as f:
    f.write("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr) + "\n")
    for r in PM["goldmoved"]:
        f.write("| " + " | ".join(fmt_row(r)) + " |\n")
with open(f"{TAB}/main_results.tex", "w") as f:
    f.write("% auto-generated by analysis/make_figures.py\n\\begin{tabular}{lll rrrrr rrr}\n\\toprule\n")
    f.write(" & ".join(hdr).replace("%", "\\%") + " \\\\\n\\midrule\n")
    for r in PM["goldmoved"]:
        f.write(" & ".join(x.replace("_", "\\_") for x in fmt_row(r)) + " \\\\\n")
    f.write("\\bottomrule\n\\end{tabular}\n")

# ---- Table: retention + runtime
ret = B["retention"]
with open(f"{TAB}/retention.md", "w") as f:
    f.write("| model | conditions checked | docs | target retained | max truncated tokens | position error (max |frac−p|) |\n|---|---|---|---|---|---|\n")
    P = {"P0": 0, "P25": .25, "P50": .5, "P75": .75, "P100": 1}
    for m in NAMES:
        rs = [r for r in ret if r["model"] == m and r["cond"] != "Random" and r["len"] != 512]
        err = max(max(abs(r["frac_min"] - P[r["cond"]]), abs(r["frac_max"] - P[r["cond"]])) for r in rs)
        f.write(f"| {NAMES[m]} | {len(rs)} | {sum(r['docs'] for r in rs)} | {sum(r['retained'] for r in rs)} | "
                f"{max(r['trunc_tok_max'] for r in rs)} | {err:.4f} |\n")
    f.write("\nRandom (released docs, untouched): target retained per length\n\n| model | task | " +
            " | ".join(str(L) for L in [256, 512, 1024, 2048, 4096, 8192, 16384, 32768]) + " |\n|---|---|" + "---|" * 8 + "\n")
    for m in NAMES:
        for t in ["passkey", "needle"]:
            d = {r["len"]: r["retained"] for r in ret if r["model"] == m and r["task"] == t and r["cond"] == "Random"}
            f.write(f"| {NAMES[m]} | {t} | " + " | ".join(str(d.get(L, "-")) for L in [256, 512, 1024, 2048, 4096, 8192, 16384, 32768]) + " |\n")

with open(f"{TAB}/runtime.md", "w") as f:
    f.write("Embedding time per condition (100 docs + 50 queries), ugcpu1 RTX 3080 Ti, fp16, from .done.json.\n\n"
            "| model | length | s / condition (median) | peak GB per GPU (max) | GPUs |\n|---|---|---|---|---|\n")
    agg = {}
    for d in B["done"]:
        agg.setdefault((d["model"], d["len"]), []).append(d)
    for (m, L), ds in sorted(agg.items(), key=lambda x: (list(NAMES).index(x[0][0]), x[0][1])):
        sec = np.median([x["seconds"] for x in ds if x["seconds"] is not None])
        pk = max(max(x["peak_gb"] or [0]) for x in ds)
        f.write(f"| {NAMES[m]} | {L} | {sec:.1f} | {pk:.1f} | {len(str(ds[0]['gpus']).split(','))} |\n")
    tot = sum(x["seconds"] or 0 for x in B["done"])
    f.write(f"\nTotal embedding time over all {len(B['done'])} cached conditions: {tot / 3600:.2f} GPU-group hours (excl. model loading).\n")

# ---- Qualitative failure cases (gold-moved): gold at p loses to a distractor
def short(s, n=95):
    return s if s is None or len(s) <= n else s[:n] + "…"


with open(f"{TAB}/failure_examples.md", "w") as f:
    f.write("Gold-moved failures: query, the gold target placed at position p, and the distractor that ranked first "
            "(its own target sentence shown). Scores are cosine similarities.\n\n")
    for (m, t, L, c) in [("mistral_ntk", "needle", 16384, "P75"), ("mistral_ntk", "needle", 8192, "P25"),
                         ("e5base4k", "needle", 4096, "P100"), ("e5rope_se", "needle", 2048, "P100"),
                         ("e5base4k", "passkey", 2048, "P100")]:
        rows = [r for r in cells[(m, t, L, c)] if not r["gm_correct"]]
        p0 = {r["qid"]: r for r in cells[(m, t, L, "P0")]}
        f.write(f"\n**{NAMES[m]}, {t}, {L} tokens, {c}** — {len(rows)}/50 queries fail here; "
                f"{sum(p0[r['qid']]['gm_correct'] for r in rows)} of them are correct at P0.\n\n")
        for r in rows[:2]:
            f.write(f"- Q: *{B['queries'][t + '/' + r['qid']]}*  \n  gold target ({c}, rank {r['gm_rank']}, score {r['gm_gold_score']:.3f}): "
                    f"\"{short(B['targets'][t + '/' + r['gold']])}\"  \n  top-1 distractor (score {r['gm_best_other_score']:.3f}): "
                    f"\"{short(B['targets'][t + '/' + r['gm_best_other']])}\"  \n  same gold at P0: rank {p0[r['qid']]['gm_rank']}, "
                    f"score {p0[r['qid']]['gm_gold_score']:.3f}\n")
print("wrote", sorted(os.listdir(FIG)), sorted(os.listdir(TAB)))
