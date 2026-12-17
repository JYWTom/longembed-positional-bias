# Lost in the Middle of the Embedding? Position-Controlled Evaluation of Long-Context Embedding Models

COMP4221 NLP course project (Track 3: evaluation and reliability), HKUST, Fall 2026.
Karif Ng, Yuk Wan Jong, Darren Tan Zhi Jie.

- **Report:** [`report/main.pdf`](report/main.pdf) (ACL format; LaTeX source in `report/`)
- **Slides:** [`presentation/positional_bias_talk.pptx`](presentation/positional_bias_talk.pptx); speaker script in `presentation/speaker_notes.md`
- **Video:** TODO: add the video presentation link

## What we did

LongEmbed ([Zhu et al., 2024](https://github.com/dwzhu-pku/LongEmbed)) scores long-context embedding models on synthetic retrieval tasks. In these tasks one target sentence sits at a random position in each document, and the score is averaged over positions. We remove the target and re-insert it at 0, 25, 50, 75 and 100% of the document, measured in each model's own tokens. Queries, the 100-document candidate pools and the scoring stay unchanged. We then measure Acc@1 per position.

Models:
- E5-Base + Tuning (4k)
- E5-RoPE-Base + SelfExtend (4k)
- E5-Mistral + NTK (32k)

Tasks: passkey and needle, 50 queries per length.

Main findings (gold-moved design, see the report):
- **Baseline reproduced:** our pipeline matches the paper's random-position scores within 2 points for all 6 model/task pairs.
- **Strong primacy:** with the target first, Acc@1 is 100% in 20 of 22 settings. The same target at the end of a 4k needle document drops to 8% for E5-Base.
- **U-shape only for E5-Mistral:** its Middle-vs-Edge Gap grows from 13 points (1k) to 52 points (8k–16k), Holm-corrected p < 0.001.
- **No recency for the 110M encoders:** they show primacy without recency.
- **A control rules out re-insertion artefacts:** the untouched released documents show the same patterns.
- **Exploratory fine-grained sweep** (2, 5, 10, 90, 95, 98%): for E5-Mistral the edge advantage covers only the exact first and last sentence. Needle 8k accuracy is 96% at P0 but 2% at P5 (report Appendix E).

## Repository layout

| Path | Contents |
|---|---|
| `code/` | Frozen experiment pipeline (spec v1, `docs/NextSteps.md` §2). `build_positions.py` (position-controlled documents and retention check), `run_job.py` (embedding and Acc@1, using the authors' LongEmbed code unchanged), `launch.py` + `gpu_hold.py` (multi-GPU scheduler), `metrics.py` (pre-registered metrics, bootstrap, Holm), `common.py` (models and settings). |
| `code_fine/` | Exploratory fine-grained position sweep (P0, P2, P5, P10, P25, …, P98, P100). `common.py` is `code/common.py` plus an override block at the end. `fine_run.sh` covers the 110M models and `mistral_run.sh` covers E5-Mistral. Both include an environment-reproduction check. |
| `env/` | `requirements-le.txt` (exact package versions) and `setup_le.sh` (environment setup). |
| `results/goldmoved/`, `results/allmoved/` | Metric tables written by `metrics.py`: `summary.md`, `position_metrics.csv`, `h2.csv`, `random_gate.csv`, `acc_table.csv`. |
| `analysis/` | Report figures and tables (`make_figures.py`, `make_tex.py`, `make_fine.py`), sanity checks on the embedding cache (`p0_diag.py` → `p0_diagnostics.txt`), and cache export (`export_bundle.py`). |
| `logs/` | Launcher history and run logs of the November runs. |
| `report/` | ACL LaTeX source, figures, tables and the compiled PDF. |
| `presentation/` | Slide deck, its generator (`build_deck.js`), charts (`charts/make_charts.py`), slide renders, `DESIGN_NOTES.md`. |
| `docs/` | Project proposal and the experiment spec / planning notes written after the TA feedback. |

## Reproducing

All runs used HKUST CSE GPU servers (RTX 3080 Ti 12 GB, CUDA 11.8, fp16).

1. **Environment** (Python 3.10):
   ```bash
   bash env/setup_le.sh
   ```
   This clones [LongEmbed](https://github.com/dwzhu-pku/LongEmbed) and installs `torch 2.0.1`, `transformers 4.38.2`, `xformers 0.0.22` and `flash-attn 2.4.2`. We used LongEmbed commit `033dc4a18e2da7b87d0e388c5b975cabe19c2fdc`, unmodified. Exact versions are in `env/requirements-le.txt`. `code/common.py` defaults to the server path we used (`/localdata/ywjong/longembed`); set `LE_ROOT` to change it.
2. **Data and models:** download the LongEmbed `passkey` and `needle` configs from HF `dwzhu/LongEmbed`, and the models `dwzhu/e5-base-4k`, `dwzhu/e5rope-base` and `intfloat/e5-mistral-7b-instruct`.
3. **Build** the position-controlled documents. This runs on CPU and exits non-zero on any retention failure.
   ```bash
   cd code && python build_positions.py
   ```
4. **Embed and score.** This step is idempotent: completed conditions are skipped.
   ```bash
   python launch.py --gpus 0,1,2,3,4,5
   ```
   For a single job:
   ```bash
   python run_job.py --model e5base4k --task needle --len 4096 --conds Random,P0,P25,P50,P75,P100
   ```
5. **Metrics:**
   ```bash
   python metrics.py
   ```
   This writes `results/{goldmoved,allmoved}/`.
6. **Report assets:**
   ```bash
   python analysis/export_bundle.py > analysis/bundle.json
   ```
   Run this on the GPU server. It reads the embedding cache and writes a compact JSON. Then, locally:
   ```bash
   python analysis/make_figures.py && python analysis/make_tex.py
   ```
   Then compile `report/main.tex` with pdflatex and bibtex.

The full grid (188 conditions) takes about 3.8 hours of embedding time. Re-running conditions on different GPUs, or in the environment rebuilt in December, gives identical top-1 rankings.

## Data

LongEmbed's dataset card and repository state no license. We use the data for non-commercial research only and do not redistribute it. The needle haystacks are Paul Graham essays, so this repository contains no documents, neither released nor modified. Rebuild them with the scripts above. The cache exports `analysis/bundle*.json` contain query and target text and are excluded for the same reason.

## Acknowledgements

We thank the course TA for feedback on the proposal. We used Claude (Anthropic) as an assistant for code and for drafting text and figures; all results were checked by the authors.
