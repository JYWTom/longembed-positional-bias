# Next Steps — Positional Bias in Long-Context Embedding Models

*Response to TA feedback on the proposal (COMP4221 NLP, Track 3). Prepared 2026-11-12; revised after proofread.*

The TA likes the core idea (same target, moved to controlled positions, report curves + middle-vs-edge gaps). The feedback is about **rigor**: our baseline, how we define "position", and how we report statistics. Nothing in the research question needs to change. Below: (1) what each TA point means for us, (2) the frozen experiment spec, (3) the build order, (4) who does what, (5) the final report/presentation checklist.

Naming used throughout: models are **E5-Base + Tuning (4k)**, **E5-RoPE-Base + SelfExtend (4k)**, **E5-Mistral + NTK (32k)** (the proposal's "E5Base" = E5-Base). Position conditions are **P0, P25, P50, P75, P100**. "Tom" = Yuk Wan JONG.

---

## 1. TA points → what we change

| # | TA asked for | Gap in current proposal | Our change |
|---|---|---|---|
| 1 | Reproduce the random-position baseline in our own pipeline | We compare against the paper's Table 2 numbers (67.3 / 73.5 / 93.8 …), which are **aggregates over the 8 lengths 256–32k** (likely the mean; the paper doesn't state it explicitly), not 4k-only. The paper gives per-length results only as figures. | Run the **original released test sets unchanged** through our pipeline → the "Random" condition. Sanity gate: run Random on all 8 lengths and match the paper's Table 2 aggregates within ~±2 pts. Our 4k/16k Random results are the baseline the position conditions are compared to. |
| 1 | Keep queries / candidates / distractors / scoring fixed | Not stated | Same 50 queries, same 100-document candidate pool per (task, length), same Acc@1 code for every condition. Only the target's location changes (§2.2). |
| 1 | Remove original target before reinserting; exactly one target per doc | Not stated | Strip the target with an exact-string match, assert count == 0, reinsert, assert count == 1. Log failures; do not silently drop. |
| 2 | Validate target survives tokenizer / special tokens / truncation | Not addressed. LongEmbed lengths are nominal: a word cap of 0.75 × nominal tokens, with no tokenizer named (verified, §2.1). The real token count differs per model, so a P100 target can be **truncated away** if a doc plus prefix exceeds the model's limit. | Per-model **retention check** on the final assembled model input (incl. `passage:` prefix / instruction, [CLS]/[SEP]/EOS): confirm every target token lies inside the kept window. |
| 2 | Define 100% precisely; report position in model tokens | "100% of the document" is ambiguous | See §2.2: position = fraction of the (truncated) haystack length, measured in that model's tokens. Report both the nominal bin and the actual token offset. |
| 2 | Separate within-model vs cross-model effects | Models differ in size (110M vs 7B) *and* extension method | Headline claims are **within-model** (position curve per model). Cross-model comparisons are labelled descriptive only. Add a within-model length sweep for H2 (§2.4). |
| 3 | Small dev set, frozen preprocessing, paired intervals | No dev split; no uncertainty | Dev = a **separately generated** set (§2.1), so the released test sets stay intact. Freeze code + config (git tag) before running on test. Bootstrap over queries with all 5 positions of a query resampled together. |
| 4 | Pre-define middle-vs-edge contrast & retention denominator | Metrics named but not defined | Formulas fixed in §2.5 before any test run. |
| 4 | Hardware/runtime, full citations, redistribution terms | Missing | §2.6, §2.7. |
| 5 | Final presentation/evaluation: baselines, curves, retention checks, pool definitions, uncertainty, failure cases | — | Checklist in §5. |

---

## 2. Frozen experiment spec (v1)

### 2.1 Data
- Source: LongEmbed release (HF `dwzhu/LongEmbed`, configs `passkey`, `needle`; files `{config}/{corpus,queries,qrels}.jsonl` with fields `doc_id, text, context_length, qid`). Use as released. **Verified** per length and task: **50 queries, 100 candidate documents, 50 qrels** — so 50 of the 100 docs are pure distractors that no query points to.
- Templates (verified on the 256 split):
  - Passkey filler: "The grass is green. The sky is blue. The sun is yellow. Here we go. There and back again." repeated. Target: "{Name}'s pass key is {NNNNN}. Remember it. {NNNNN} is the pass key for {Name}." on its own line. Query: "what is the passkey for {Name}?" (380/400 queries match exactly; check the other 20).
  - Needle: 100 GPT-4-written facts, each inserted on its own line into Paul Graham essays; queries are natural questions about the fact.
  - The generation code is **not released** (repo has loaders only), so we write our own remove/reinsert code from these templates.
- Lengths: **4k** for all three models; **16k** additionally for E5-Mistral + NTK; **1k, 2k** (and 8k for E5-Mistral if time) for the H2 sweep (§2.4); all 8 lengths for the Random reproduction gate.
- Lengths are **nominal**. **Verified** from the paper (§3.2): word count is capped at 0.75 × {256 … 32768}, with no tokenizer named. Measured on the 256 split: passkey ≈ 183 words ≈ 238 BERT tokens ≈ 250 Mistral tokens. So real token counts sit slightly *under* the nominal length. A 4k doc probably fits in 4096 E5-Base tokens, but the prefix and special tokens make it tight. Hence the per-model handling and retention check in §2.2 (only the 256 split was measured; check 4k/16k on download).
- Candidate pool per (task, length) = **all 100 documents of that task at that length**, exactly as LongEmbed scores it.
- **Dev set**: do not take queries out of the released test sets (at 50 queries, one query = 2 Acc@1 points, and removing docs would change the pool). Instead, **the position conditions at length 512 are the dev set**. 512 is not an analysis length; it is used only, untouched, in the Random gate. All debugging uses dev only; the 512 position results are never reported as findings.

### 2.2 Position construction (the key definition)
For each model *m* with max input length *L_m* (4096 or 32768) and its prefix/instruction overhead *o_m*:

1. Remove the original target sentence *t* from the haystack *h* → *h'*.
2. Usable budget *B_m = L_m − o_m − special tokens*. If `tokens(h') + tokens(t) > B_m`, truncate *h'* from the end so it fits. Log the number of tokens removed per doc (truncation makes P-conditions slightly shorter than Random; we report this).
3. Split *h'* at **sentence boundaries** only (never mid-word).
4. Insert *t* so that the number of model tokens **before** *t* is ≈ *p · |h'|*, where |h'| is the model-token length of the (possibly truncated) haystack, *p ∈ {0, 0.25, 0.5, 0.75, 1.0}*, snapped to the nearest sentence boundary.
   - **P0** = *t* is the first sentence.
   - **P100** = *t* is the last sentence of the truncated document and ends inside the kept window.
5. Re-tokenize the assembled input (token counts are not additive across a join) and run the retention check on it.
6. Record actual start-token offset and its fraction; this, not the nominal bin, goes on the x-axis of plots.
7. **Distractors: two designs, both computed from the same embeddings.**
   - **A, gold-moved (primary, matches the TA's "distractors unchanged").** For each query, only its own gold document is moved to *p*; the other 99 candidates keep their released text and Random embeddings.
   - **B, all-moved (secondary).** All 100 documents are rebuilt at *p*.
   - Why both: in Needle every document at a length shares the same essay and differs only in the fact. Under B the documents differ in content alone, which makes retrieval artificially easy. On dev, every B condition scored above Random (E5-Base needle 90–98 vs 76). Under A, Random falls inside the P0–P100 range, as it should (dev: 58–100 vs 76).
   - Cost: A needs no extra GPU time, since gold-at-*p* embeddings come from B's run and distractor embeddings from Random.

Consequence: inputs differ slightly per model because tokenizers differ. That is intended — position is a property of what the model actually sees. Every model gets the **same source haystack and the same target**; only the truncation point and the insertion offset differ.

### 2.3 Conditions
| Condition | What |
|---|---|
| Random (reproduction) | Original released docs, untouched |
| P0, P25, P50, P75, P100 | Controlled re-insertion per §2.2 |

Models: E5-Base + Tuning (4k), E5-RoPE-Base + SelfExtend (4k), E5-Mistral + NTK (32k). Use the LongEmbed repo's model configs/prompts unchanged (SelfExtend group/window sizes, NTK scaling factor, E5-Mistral instruction).

### 2.4 Testing H2 within-model (addition)
H2 (larger context → more positional variance) currently rests on one model at two lengths. Cheap fix: also run the two 110M models at **1k and 2k**, and E5-Mistral at 4k/8k/16k if time. Then H2 is a within-model trend for every model, not a 7B-vs-110M comparison.

### 2.5 Metrics (pre-registered)
Let *A(Pk)* = Acc@1 at condition Pk (on the test set). *n* = 50 queries per (task, length).

- **Position curve**: *A(P0)…A(P100)* for each model/task, each with a 95% bootstrap CI (shared query resamples across positions).
- **Middle-vs-Edge Gap (MEG, primary contrast)**: `MEG = mean(A(P0), A(P100)) − mean(A(P25), A(P50), A(P75))`. Positive = lost-in-the-middle. H1 is supported if MEG > 0 and its paired-bootstrap 95% CI excludes 0.
- **Edge contrasts (to separate U-shape from primacy alone)**: `Primacy = A(P0) − A(P50)`, `Recency = A(P100) − A(P50)`. H1's U-shape requires both > 0; MEG > 0 with only Primacy > 0 is reported as primacy bias.
- **Positional Variance (PV)**: population SD over the 5 values *A(Pk)*, plus range `max − min`. Because SD is inflated by sampling noise (≈7 pts at n = 50, A ≈ 0.5), we also report a **noise floor**: PV under random permutation of position labels within each query.
- **Relative Retention Score (RRS)**: `RRS(Pk) = A(Pk) / A(P0)`. **Only reported when A(P0) ≥ 0.10**; otherwise "n/a". The absolute drop `A(Pk) − A(P0)` is always reported.
- **H2**: `ΔPV = PV(longer length) − PV(shorter length)` (and ΔMEG), same model. Different lengths use different queries, so we **bootstrap each length independently** (paired across positions within length) and take the difference of the resampled statistics.
- **Uncertainty**: 10,000 bootstrap resamples of query IDs; each resample keeps all 5 positions of a query together. Also an exact McNemar test for P50 vs P0 per model/task.
- **Multiple comparisons**: to limit them, the primary test per (model, task, length) is MEG only (≥ 6 tests), **Holm-corrected**. Everything else is descriptive.

(Renamed vs the proposal: none — we keep "Positional Variance" and "Relative Retention Score", now with fixed definitions.)

### 2.6 Hardware / runtime (**measured** 2026-11-12)
Machine: `ugcpu2.cse.ust.hk`, 1 × RTX 3090 24 GB, PyTorch 2.14 + CUDA 12.6, transformers 4.49, fp16, SDPA attention, batch 1. Each figure is the mean of 5–10 forward passes after warm-up, on random token ids (runtime depends only on length). Workload per (model, length) = 2 tasks × 6 conditions × 100 docs = 1,200 doc embeddings; the 50-query embeddings are negligible.

| Model | Length | Time / doc | Peak GPU mem | 1,200 docs |
|---|---|---|---|---|
| E5-Base + Tuning (110M) | 4k | 0.027 s | 0.3 GB | ~30 s |
| E5-Mistral + NTK (7B) | 4k | 1.17 s | 13.7 GB | ~25 min |
| E5-Mistral + NTK (7B) | 16k | 7.46 s | 15.6 GB | ~2.5 h |

- E5-RoPE-Base + SelfExtend is the same size as E5-Base, so expect a similar cost (SelfExtend adds some attention overhead). Not measured.
- E5-Mistral fits on **one** 24 GB card at 16k, so we don't need an A100. The 32k Random reproduction (200 docs) has not been measured; expect roughly 4× the 16k time per doc.
- Total for the full plan, including the Random gate and the H2 sweep, is about **4–6 GPU-hours** on one 3090.
- Environment: `/localdata/ywjong/` on ugcpu2 (mode 700). It holds the venv `longembed/.venv`, the HF cache `hf/` (`dwzhu/e5-base-4k`, `intfloat/e5-mistral-7b-instruct`) and `longembed/time_embed.py`.
- Still to check: SDPA with the repo's NTK patch, and that SelfExtend is applied. Note that ugcpu2's GPUs are shared and several were busy, so pick a free card with `nvidia-smi` and cache all document embeddings to disk.

### 2.7 Parallel execution on ugcpu1 (6 × RTX 3080 Ti 12 GB)
We use ugcpu1 because ugcpu2's GPUs are heavily used by others and ugcpu1's were idle (fastest to finish). Embedding is embarrassingly parallel, so the run is split into independent jobs that `code/launch.py` schedules over all 6 GPUs.

**Why GPU pairs.** E5-Mistral needs 13.7 GB at 4k and 15.6 GB at 16k, which is more than one 12 GB card. Each E5-Mistral job is therefore **sharded over 2 GPUs** (`device_map="auto"`, ≤ 10 GiB per card). The 110M models take 1 GPU each. Measured on ugcpu1 pairs (fp16, batch 1):

| Model | Length | Per doc | Peak mem per GPU |
|---|---|---|---|
| E5-Base + Tuning | 4k | 0.024 s | 0.3 GB (1 GPU) |
| E5-Mistral + NTK | 4k | 1.19 s | 6.8 / 7.4 GB (pair) |
| E5-Mistral + NTK | 16k | 8.2 s | 8.7 / 9.1 GB (pair) |
| E5-Mistral + NTK | 32k | 11.6 s | 8.1 / 8.5 / 7.6 GB (**3 GPUs**) |

Pair speed is the same for same-switch pairs (0,1), (4,5) and a cross-CPU pair (2,3), so all 3 pairs are usable. At **32k, E5-Mistral runs out of memory on a pair** even with FlashAttention-2 (the MLP intermediate alone is 0.9 GB per layer), so the two 32k Random jobs each take a whole 3-GPU CPU node. These two jobs only appear in the Random gate.

**Job unit** = (model, task, length, conditions).
- E5-Mistral at ≥ 4k: one condition per job, so the long work spreads over pairs.
- Everything else: all conditions of a (model, task, length) in one job, so the model loads once.
- Grid: Random at all 8 lengths × 3 models × 2 tasks (gate). P0–P100 at 1k/2k/4k for all models, plus 8k/16k for E5-Mistral (test). P0–P100 at 512 (dev).

**Pipeline** (`code/`):
1. `build_positions.py` (CPU): builds every condition per model tokenizer **before** any GPU work and writes the retention table. It exits non-zero on any retention failure.
2. `launch.py`: queue sorted longest-first, with **GPU reservation**. Each allowed GPU showing < 1 GB used by others is claimed one at a time as it frees up, by a holder process (`gpu_hold.py`, ~10 GB).
   - While one of our jobs runs on a claimed GPU, the holder shrinks to ~0.5 GB but stays on the card, then grows back afterwards. A claimed GPU is never released between our jobs.
   - Claimed GPUs are released as soon as no queued work is left. Holders exit by themselves if the launcher dies, so a crash can't lock GPUs.
   - Head-of-line rule: if the largest waiting job (e.g. 32k, needing 3 GPUs) has waited > 20 min, smaller jobs stop taking GPUs until it fits.
   - Pairs are taken within a NUMA node where possible, and jobs run under `nice 10`.
   - On CUDA OOM (e.g. a neighbour's process growing), a job backs off 2 min and is retried, with one more GPU while < 3, up to 4 tries. Other failures are retried once.
   - `--deadline 08:30`: no new jobs start after that, and `metrics.py` runs on whatever finished, so partial results are always there in the morning.
   - All of this was tested on ugcpu1 with a simulated other user and simulated OOMs.
3. `run_job.py`: loads the model through the authors' LongEmbed code (pinned env: torch 2.0.1, transformers 4.38.2, xformers 0.0.22, flash-attn 2.4.2), embeds docs and queries, and scores Acc@1.
   - It writes embeddings, per-query results and a `.done.json` (input hash, code hash, GPU ids, seconds, peak memory).
   - It is **idempotent**: completed conditions are skipped, so a crash just needs a relaunch.
4. `metrics.py` (CPU): the §2.5 metrics from the cache only.

**Scheduling.** `code/night.sh` runs in tmux session `night` on ugcpu1. It sleeps until **00:00 HKT**, launches all jobs on GPUs 0–5, then runs `metrics.py`. Everything runs in tmux, so SSH drops (moving around campus) don't affect it.

**Expected time.** The queue is 72 jobs:
- 2 three-GPU jobs (32k), about 20 min each, run side by side.
- 42 pair jobs, about 312 pair-minutes, so ~105 min over 3 pairs.
- 28 single-GPU jobs, about 32 GPU-minutes.
- Wall-clock **≈ 2.2 h**, so done by about **02:15 HKT**; `metrics.py` then writes `results/{goldmoved,allmoved}/`.

**Determinism (checked).** E5-Base needle P50 re-run on GPU 4 (originally GPU 5) and E5-Mistral needle P50 re-run on GPUs 0,1 (originally 3,4) both gave **identical** per-query top-1 results.

### 2.7a Status (2026-11-12, 16:22 HKT)
- [x] Pinned LongEmbed env on ugcpu1 (`.venv-le`), models and data in `/localdata/ywjong` (mode 700)
- [x] All conditions built for all models: **0 retention failures, 0 truncation** (4k docs reach 3,826 BERT tokens out of 4,096). Positions hit their targets within 0.005.
  - In Random, the 4k models lose the target at ≥ 8k because the encoder truncates, as in the paper: 8k keeps 44–55/100, 16k 26–27/100, 32k 9–10/100.
- [x] Dev run (512) on all 3 models and both tasks: pipeline OK, SelfExtend/NTK patches applied, no missing weights.
- [x] Determinism check passed.
- [x] Overnight run scheduled: tmux `night` on ugcpu1 starts 00:00 HKT. Log: `/localdata/ywjong/longembed/logs/night.log`. 58 of 72 jobs remain (14 finished during launcher tests). Per-job logs are in `logs/jobs/`, the job history in `logs/launcher.tsv`.
- [x] Overnight run finished 01:17 HKT (2026-11-13): 64/72 jobs OK. All 8 failures were E5-RoPE + SelfExtend (both 4k jobs and Random at 8k/16k/32k), caused by OOM at batch 4 on 12 GB cards.
- [x] Re-ran those 8 at batch 1 (`rerun_e5rope4k.sh`, `rerun_e5rope_long.sh`; fixed code in `code_fix/`, overnight code kept as `code_v1/`), all rc=0 by 01:25. Batch-size check: 2k Random batch 1 vs batch 4 gives min cos ≥ 0.999997 and the same Acc@1.
  - Fix: `batch_by_len` (batch 1 at ≥ 4k) for e5rope_se, `shard=True` only for Mistral, `LE_CACHE`/`LE_BATCH` overrides. Local `code/` and ugcpu1 `code/` both have the fix (v1 kept on ugcpu1 as `code_v1/`).
- [x] Random gate: **all 6 pass** (±2 pts vs Table 2). E5-Base passkey/needle 67.2/41.5 (paper 67.3/41.5), E5-RoPE 73.5/53.5 (73.5/53.5), Mistral 92.0/67.2 (93.8/66.8).
- [x] Results copied locally to `results/{goldmoved,allmoved}/`, key logs to `logs/`.
- [ ] Review `results/goldmoved/summary.md`. First reads: Mistral needle U-shape grows with length (MEG 13 → ~52 at 8k–16k); E5-RoPE needle shows strong primacy with no recency (P100 16–26% at 1–2k); passkey is near ceiling for the RoPE models. **P0 = 100% in almost every row**, so check a few P0 docs by eye before writing it up.

### 2.8 Citations & licensing
(Venues below verified against ACL Anthology / NeurIPS / ICML pages.)
- Dawei Zhu, Liang Wang, Nan Yang, Yifan Song, Wenhao Wu, Furu Wei, Sujian Li. *LongEmbed: Extending Embedding Models for Long Context Retrieval*. EMNLP 2024 (main), pp. 802–816.
- Liu et al., *Lost in the Middle: How Language Models Use Long Contexts*, TACL vol. 12, 2024.
- Reagan J. Lee, Samarth Goel, Kannan Ramchandran. *Quantifying Positional Biases in Text Embedding Models*. NeurIPS 2024 Workshop on Attributing Model Behavior at Scale (ATTRIB); arXiv:2412.15241. (Author order differs between arXiv and the NeurIPS page, which puts Goel first; we follow arXiv.)
- Liang Wang, Nan Yang, Xiaolong Huang, Linjun Yang, Rangan Majumder, Furu Wei. *Improving Text Embeddings with Large Language Models*. ACL 2024 (long), pp. 11897–11916. (E5-Mistral)
- Hongye Jin et al. *LLM Maybe LongLM: SelfExtend LLM Context Window Without Tuning*. ICML 2024, PMLR 235.
- Also: E5 (Wang et al., 2022); RoPE (Su et al., 2021); Position Interpolation (Chen et al., 2023); NTK-aware scaling (bloc97, 2023; see also Peng et al., YaRN, 2023).
- Licensing (**verified**): neither the HF dataset card nor the GitHub repo `dwzhu-pku/LongEmbed` states any license. This corrects the proposal's "released for research use". We will email the authors, or state in the report that we use it for non-commercial research and do not redistribute it. Paul Graham essays (Needle haystack) are copyrighted — **we do not redistribute modified documents**; we release only generation scripts + seeds so others can rebuild them.

---

## 3. Build order (Tom — "set the experiment")

1. **Env + data**: clone LongEmbed repo, install its eval deps, download `passkey`/`needle` at all 8 lengths.
2. **Reproduce Random** with all 3 models on all 8 lengths → compare to the paper's Table 2 aggregates. *Gate: within ~±2 pts before moving on.*
3. **Target extraction**: regex/template for passkey sentence and needle fact; remove + assert 0 / reinsert + assert 1.
4. **Position builder** per §2.2, per model tokenizer, rebuilding all 100 pool docs; write the retention checker.
5. **Dev dry-run** of all conditions on the generated dev set; inspect a few P0/P100 docs by eye.
6. **Freeze**: git tag `v1-frozen`, save config (seeds, dev generation, positions, model settings).
7. Hand off to Darren to run the test sets; Karif runs the metrics/bootstrap script on cached outputs.

Suggested repo layout:
```
data/            # downloaded + generated (gitignored)
src/build_positions.py
src/check_retention.py
src/run_eval.py         # wraps LongEmbed/MTEB scoring, caches embeddings
src/metrics.py          # Acc@1, MEG, PV, RRS, bootstrap, McNemar, Holm
configs/v1.yaml
results/
```

## 4. Roles (updated)
- **Tom (Yuk Wan JONG)**: steps 1–6 above, retention checks, frozen config.
- **Darren**: GPU booking + runtime estimate, full test runs, embedding cache.
- **Karif**: `metrics.py` (pre-registered formulas), plots, failure-case analysis, citations/licensing section.

## 5. Final report/presentation checklist (from TA point 5)
- [ ] Reproduced Random baseline vs paper Table 2, per model/task
- [ ] Position curves with 95% bootstrap CIs (x-axis = actual token fraction)
- [ ] Retention-check table (target survived for all inputs, per model), plus tokens truncated
- [ ] Candidate-pool definition (100 docs, all repositioned) and query count per task/length
- [ ] MEG, Primacy/Recency, PV (with noise floor), RRS/absolute-drop table with CIs, Holm-corrected p-values
- [ ] Position-sensitive failure examples (query, doc position, top-1 wrong doc)
- [ ] Within-model findings clearly separated from cross-model observations
- [ ] Hardware/runtime actually used
