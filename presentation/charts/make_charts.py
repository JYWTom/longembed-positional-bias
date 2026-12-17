"""Make the chart PNGs used in positional_bias_talk.pptx.

All numbers are read from the project's result files: results/goldmoved/*.csv and
analysis/tables/natural_position_control.md (the same table the report uses).

Visual system (see presentation/DESIGN_NOTES.md):
  * hue = model, always: E5-Base #0072B2, E5-RoPE #009E73, E5-Mistral #D55E00
    (Okabe-Ito, same as the report figures);
  * lightness + marker shape = document length, within one model's hue;
  * the middle positions (P25-P75) sit on a light grey band;
  * type is Franklin Gothic Book (the deck's body face), sized so that axis text
    is >= 14 pt once the PNG is placed on the slide.

Run:  python make_charts.py   (needs numpy + matplotlib)
"""
import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.colors import to_hex, to_rgb  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GOLD = os.path.join(ROOT, "results", "goldmoved")

# ---- palette (keep in sync with build_deck.js HEX) ----
MODEL_COL = {"e5base4k": "#0072B2", "e5rope_se": "#009E73", "mistral_ntk": "#D55E00"}
INK = "#18202B"
GRAPHITE = "#55606E"
RULE = "#D4D9DF"
BAND = "#EEF1F4"   # middle-position band
MARKERS = ["o", "s", "^", "D", "v"]

# ---- type: the deck's face if this machine has it (Office ships it), else DejaVu ----
FONT = "DejaVu Sans"
for d in ["/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts",
          "/Library/Fonts", os.path.expanduser("~/Library/Fonts"), "C:/Windows/Fonts"]:
    p = os.path.join(d, "Franklin Gothic Book.ttf")
    if os.path.exists(p):
        font_manager.fontManager.addfont(p)
        q = os.path.join(d, "Franklin Gothic Demi.ttf")
        if os.path.exists(q):
            font_manager.fontManager.addfont(q)
        FONT = "Franklin Gothic Book"
        break

plt.rcParams.update({
    "font.family": FONT,
    "font.size": 19,
    "axes.edgecolor": GRAPHITE,
    "axes.labelcolor": INK,
    "axes.linewidth": 1.2,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.labelsize": 18,
    "ytick.labelsize": 18,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 20,
    "axes.titleweight": "normal",
    "axes.titlecolor": INK,
    "axes.titlelocation": "left",
    "legend.frameon": False,
    "legend.fontsize": 17,
    "legend.title_fontsize": 17,
})

MODELS = {
    "e5base4k": "E5-Base + Tuning (4k, 110M)",
    "e5rope_se": "E5-RoPE + SelfExtend (4k, 110M)",
    "mistral_ntk": "E5-Mistral + NTK (32k, 7B)",
}
SHORT = {"e5base4k": "E5-Base", "e5rope_se": "E5-RoPE", "mistral_ntk": "E5-Mistral"}
POS = ["P0", "P25", "P50", "P75", "P100"]
X = [0, 25, 50, 75, 100]


def ramp(hexcol, n):
    """n shades of one hue, light (short docs) to dark (long docs)."""
    if n == 1:
        return [hexcol]
    base = to_rgb(hexcol)
    out = []
    for i in range(n):
        t = -0.42 + 0.80 * i / (n - 1)  # <0 tint with white, >0 shade with black
        if t < 0:
            c = [b + (1 - b) * (-t) for b in base]
        else:
            c = [b * (1 - t) for b in base]
        out.append(to_hex(c))
    return out


def ci(s):
    lo, hi = s.strip("[]").split(",")
    return float(lo), float(hi)


def load_metrics():
    rows = {}
    with open(os.path.join(GOLD, "position_metrics.csv")) as f:
        for r in csv.DictReader(f):
            rows[(r["model"], r["task"], int(r["len"]))] = r
    return rows


def load_random():
    rnd = {}
    with open(os.path.join(GOLD, "acc_table.csv")) as f:
        for r in csv.DictReader(f):
            if r["cond"] == "Random":
                rnd[(r["model"], r["task"], int(r["len"]))] = float(r["acc1"])
    return rnd


M = load_metrics()
R = load_random()


def lens_for(model, task):
    return sorted(L for (m, t, L) in M if m == model and t == task)


def lab(L):
    return f"{L // 1024}k"


def curve(ax, model, task, L, color, show_random=True, label=None, dx=0.0, marker="o"):
    r = M[(model, task, L)]
    y = [float(r[f"A_{p}"]) for p in POS]
    cis = [ci(r[f"A_{p}_ci"]) for p in POS]
    err = [[yy - c[0] for yy, c in zip(y, cis)], [c[1] - yy for yy, c in zip(y, cis)]]
    xs = [x + dx for x in X]
    ax.errorbar(xs, y, yerr=err, color=color, lw=3.0, marker=marker, ms=9, capsize=0,
                elinewidth=1.8, label=label, zorder=3, mec="white", mew=1.2)
    if show_random and (model, task, L) in R:
        ax.axhline(R[(model, task, L)], color=GRAPHITE, ls=(0, (4, 3)), lw=1.6, zorder=1)


def style(ax, ylabel=True, numeric_x=False):
    ax.axvspan(12.5, 87.5, color=BAND, zorder=0, lw=0)
    ax.set_xticks(X)
    ax.set_xticklabels([str(x) for x in X] if numeric_x else POS)
    ax.set_ylim(-3, 106)
    ax.set_xlim(-10, 110)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", color=RULE, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
    if ylabel:
        ax.set_ylabel("Acc@1 (%)")


def save(fig, name):
    p = os.path.join(HERE, name)
    fig.savefig(p, dpi=200, bbox_inches="tight", transparent=True)  # slide shows through
    plt.close(fig)
    print("wrote", p)


# 1. E5-Mistral needle: small multiples over length --------------------------------
def fig_mistral_needle():
    Ls = lens_for("mistral_ntk", "needle")
    fig, axes = plt.subplots(1, len(Ls), figsize=(15.5, 5.0), sharey=True)
    col = MODEL_COL["mistral_ntk"]
    for i, (ax, L) in enumerate(zip(axes, Ls)):
        curve(ax, "mistral_ntk", "needle", L, col)
        r = M[("mistral_ntk", "needle", L)]
        style(ax, ylabel=(i == 0), numeric_x=True)
        ax.set_title(f"{lab(L)} tokens", fontsize=20, pad=30)
        ax.text(0.0, 1.03, f"MEG {float(r['MEG']):+.1f}", transform=ax.transAxes,
                fontsize=19, color=col, ha="left", va="bottom")
    fig.supxlabel("Target position P (% of model tokens)     dashed line = Random (released) baseline",
                  color=GRAPHITE, fontsize=18, y=0.0)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig_mistral_needle.png")


# 2. 110M models, needle --------------------------------------------------------------
def fig_small_needle():
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 7.0), sharey=True)
    for ax, model in zip(axes, ["e5base4k", "e5rope_se"]):
        Ls = lens_for(model, "needle")
        cols = ramp(MODEL_COL[model], len(Ls))
        for j, L in enumerate(Ls):
            curve(ax, model, "needle", L, cols[j], show_random=False, label=lab(L),
                  dx=(j - 1) * 2.2, marker=MARKERS[j])
        style(ax, ylabel=(model == "e5base4k"))
        ax.set_title(SHORT[model], color=MODEL_COL[model], fontsize=22)
        ax.legend(title="length", loc="lower left", handlelength=1.6)
    fig.supxlabel("Target position in document   (bars: 95% paired-bootstrap CI)",
                  color=GRAPHITE, fontsize=18)
    fig.tight_layout(w_pad=2)
    save(fig, "fig_small_needle.png")


# 3. Passkey, all models --------------------------------------------------------------
def fig_passkey():
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0), sharey=True)
    for ax, model in zip(axes, MODELS):
        Ls = lens_for(model, "passkey")
        cols = ramp(MODEL_COL[model], len(Ls))
        for j, L in enumerate(Ls):
            curve(ax, model, "passkey", L, cols[j], show_random=False, label=lab(L),
                  dx=(j - (len(Ls) - 1) / 2) * 1.8, marker=MARKERS[j])
        style(ax, ylabel=(model == "e5base4k"))
        ax.set_title(SHORT[model], color=MODEL_COL[model], fontsize=21)
        ax.legend(title="length", loc="lower left", ncol=2 if len(Ls) > 3 else 1,
                  handlelength=1.4, columnspacing=0.8)
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig_passkey.png")


# 4. H2: PV and MEG vs length, needle -------------------------------------------------
def fig_h2():
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 7.0))
    for model in MODELS:
        Ls = lens_for(model, "needle")
        xs = list(range(len(Ls)))
        main = model == "mistral_ntk"
        for ax, stat in zip(axes, ["PV", "MEG"]):
            y = [float(M[(model, "needle", L)][stat]) for L in Ls]
            c = [ci(M[(model, "needle", L)][f"{stat}_ci"]) for L in Ls]
            err = [[a - b[0] for a, b in zip(y, c)], [b[1] - a for a, b in zip(y, c)]]
            ax.errorbar(xs, y, yerr=err, color=MODEL_COL[model], marker="o", ms=10 if main else 8,
                        lw=3.6 if main else 2.4, capsize=0, elinewidth=1.8, label=SHORT[model],
                        mec="white", mew=1.2, zorder=4 if main else 3)
            if stat == "PV":
                nf = [float(M[(model, "needle", L)]["PV_noise_95"]) for L in Ls]
                ax.plot(xs, nf, color=MODEL_COL[model], ls=(0, (1, 2)), lw=2.0)
    allL = lens_for("mistral_ntk", "needle")
    for ax, t in zip(axes, ["Positional variance PV (pts)", "Middle-vs-edge gap MEG (pts)"]):
        ax.set_xticks(range(len(allL)))
        ax.set_xticklabels([lab(L) for L in allL])
        ax.set_xlabel("Document length (tokens)")
        ax.set_title(t, fontsize=20)
        ax.grid(axis="y", color=RULE)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, pad=6)
    axes[1].axhline(0, color=GRAPHITE, lw=1.2)
    axes[0].set_ylim(0, 40)
    axes[0].text(0, 39, "dotted = noise floor (95th pct)", ha="left", va="top", color=GRAPHITE,
                 fontsize=17)
    axes[1].legend(loc="upper left")
    fig.tight_layout(w_pad=2.5)
    save(fig, "fig_h2.png")


# 5. Natural-position control: same table as the report (analysis/tables/natural_position_control.md)
def fig_natural():
    tab = os.path.join(ROOT, "analysis", "tables", "natural_position_control.md")
    name2key = {"E5-Base": "e5base4k", "E5-RoPE": "e5rope_se", "E5-Mistral": "mistral_ntk"}
    data = {}
    for line in open(tab):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 7 and cells[1] == "needle":
            key = next(v for k, v in name2key.items() if cells[0].startswith(k))
            data[key] = [float(c.split()[0]) for c in cells[2:]]
    bins = ["0–10", "10–40", "40–60", "60–90", "90–100"]
    fig, ax = plt.subplots(figsize=(9.6, 6.2))
    w = 0.27
    for k, model in enumerate(MODELS):
        vals = data[model]
        xs = [i + (k - 1) * w for i in range(5)]
        bars = ax.bar(xs, vals, width=w * 0.9, color=MODEL_COL[model], label=SHORT[model])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}", ha="center",
                    fontsize=17, color=INK)
    ax.set_xticks(range(5))
    ax.set_xticklabels(bins)
    ax.set_xlabel("Released target position (% of model tokens)")
    ax.set_ylabel("Needle Acc@1 (%)")
    ax.set_ylim(0, 118)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", color=RULE)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.12), handlelength=1.0)
    fig.tight_layout()
    save(fig, "fig_natural_control.png")


# 6. Fine-grained sweep (exploratory), E5-Mistral needle -------------------------------
def fig_fine_sweep():
    """Reads analysis/tables/fine_grid.md (written by analysis/make_fine.py)."""
    tab = os.path.join(ROOT, "analysis", "tables", "fine_grid.md")
    pos = [0, 2, 5, 10, 25, 50, 75, 90, 95, 98, 100]
    rows = {}
    for line in open(tab):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 15 and cells[0].startswith("E5-Mistral") and cells[1] == "needle":
            rows[int(cells[2])] = [float(c) for c in cells[3:14]]
    Ls = [4096, 8192, 16384]
    cols = ramp(MODEL_COL["mistral_ntk"], len(Ls))
    fig, ax = plt.subplots(figsize=(9.6, 4.6))
    ax.axvspan(0.8, 11, color="#FFD54A", alpha=0.35, zorder=0, lw=0)   # the trough right after the start
    for k, L in enumerate(Ls):
        ax.plot(pos, rows[L], color=cols[k], lw=3.0, marker=MARKERS[k], ms=8, mec="white", mew=1.2,
                label=lab(L), zorder=3)
    ax.set_xticks([0, 10, 25, 50, 75, 90, 100])
    ax.set_xlim(-3, 103); ax.set_ylim(-3, 106); ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", color=RULE, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0, pad=6)
    ax.set_xlabel("Target start (% of model tokens)"); ax.set_ylabel("E5-Mistral needle\nAcc@1 (%)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=3, frameon=False, handlelength=1.4, columnspacing=1.2)
    fig.tight_layout()
    save(fig, "fig_fine_sweep.png")


if __name__ == "__main__":
    fig_mistral_needle()
    fig_small_needle()
    fig_passkey()
    fig_h2()
    fig_natural()
    fig_fine_sweep()
