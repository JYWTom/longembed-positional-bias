# Design notes: positional_bias_talk.pptx (v2)

v1 (deck, build script, charts and renders) is kept in `_v1_backup/`. Content, numbers, titles,
slide order and speaker notes are the same as v1. The rebuilt `speaker_notes.md` matches v1 byte for byte,
and a check of every number in the slide text found none lost or added.

## Idea
The talk is about one **target sentence** moved through a document. The deck uses that as its
single emphasis device. The highlighter colour marks the target (the dot on the position track,
the target band in a document, the target line in the passkey example) and the **one key number on each
results slide** (a real text highlight behind it). Everything else stays quiet: ink on white, hairline rules and few panels.

## Palette (`HEX` in build_deck.js)
| Role | Hex | Use |
|---|---|---|
| ink | `18202B` | all body text, key numbers |
| night | `17243A` | title and conclusion backgrounds, the one dark panel on slides 2 and 4 |
| graphite | `55606E` | secondary text, kickers, captions (6.3:1 on white) |
| rule / wash | `D4D9DF` / `EEF1F4` | hairlines; at most one tinted panel per slide; middle-position band in charts |
| marker | `FFD54A` | highlighter: target and key number, always with ink text on it (never yellow text on white) |
| E5-Base / E5-RoPE / E5-Mistral | `0072B2` / `009E73` / `D55E00` | **model identity only**, on every slide and chart (Okabe-Ito, same as report figures) |

Model colours are not used for decoration any more. In v1, vermilion was both "accent" and
"E5-Mistral", and blue was both "all-moved" and "E5-Base".

## Type
Franklin Gothic Demi (titles, labels, numbers) with Franklin Gothic Book (body), installed with
Microsoft Office on Mac and Windows. Bold is never synthesised; emphasis switches to Demi.
Sizes: title 32 pt, section heads 20–26 pt, body 16–19 pt, key numbers 44–60 pt, captions 14–16 pt.
The footer and slide number are 12 pt chrome. Kickers are sentence case, not tracked capitals.
Charts use the same Book face, sized so that axis text is at least 14 pt once placed on a slide.

## Grid
LAYOUT_WIDE 13.33 × 7.5 in. Margins 0.6 in left and right. Kicker at y 0.42, title at y 0.8, content band from y 1.8
to y 6.8, footer at y 7.0. Two-column slides split at x 6.67 with a hairline. Chart-plus-commentary slides put the
chart in 0.6–8.8 and the commentary in 9.2–12.73. Text is left-aligned everywhere except centred placeholder text.

## Charts (charts/make_charts.py)
Hue shows the model, and lightness plus marker shape show document length within that model's hue, so
lengths never borrow another model's colour (v1 used vermilion for 8k and green for 2k).
P25–P75 sits on a light band. CI caps are removed, panel titles are left-aligned, model names are set in
the model colour, and backgrounds are transparent. The Mistral small multiples use numeric
x ticks (0…100) plus an axis label, because "P100" no longer fits at the larger size.

## Per slide
1. Title: two-line 60 pt title; the position track's five targets are in the highlighter colour.
2. Motivation: cards replaced by hairline-separated statements; the question stays in a dark panel; the track highlights the middle.
3. Hypotheses: large "H1"/"H2" labels, hairline split, neutral ink sketches (no model colours).
4. Related work: cards and coloured dots replaced by ruled columns; "Our step" band.
5. Data and models: borderless table with model colour swatches (the model key for the deck); the passkey target is highlighted.
6. Position construction: numbered steps on a spine (a real sequence); the pool diagrams now show each document's target band: gold-moved has random bands with the gold at p, all-moved has every band at p.
7. Baseline: borderless table, "ours" columns tinted and in Demi; the statistics list uses rules, not cards.
8. H1 Mistral: restyled chart; **13.3 → 52.7** is highlighted and dominant; the other stats are in the Mistral colour.
9. H1 110M: **20 / 22** dominant; P100 ranges in model colours.
10. Passkey: per-model ramps; **−44 pts** highlighted; model keys.
11. H2: **+25.3** dominant, the other ΔPVs in model colours with CIs.
12. Control: check list; **91.7%** vs 44–48% as the takeaway; larger chart.
13. Failures: model-coloured headers; the failing position chip is highlighted; rank set large.
14. Limitations: 2×2 split by hairlines, no cards.
15. Conclusion: "92 points" highlighted in the title; the recommendation bullet is in the highlighter colour.
16. Appendix E: a `slide16(fineChartPath, bullets)` function, driven by `FINE_CHART` / `FINE_BULLETS`
    at the top of build_deck.js. While they are empty it draws a dashed chart placeholder (x 0.6–8.55,
    y 3.35–6.8) and three "Result pending" lines. The track shows the five measured positions (ink) and the
    denser grid (highlighter).

## Build / render
```
python charts/make_charts.py
NODE_PATH=<dir containing pptxgenjs>/node_modules node build_deck.js
# render: open a copy in Microsoft PowerPoint → Save as PDF (AppleScript) → pdftoppm -png -r 110
```
