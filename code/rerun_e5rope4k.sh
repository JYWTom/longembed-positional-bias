#!/bin/bash
# Re-run the two E5-RoPE + SelfExtend 4k jobs that failed overnight (OOM at batch 4, then a bad shard retry).
# Waits for the night run to finish (NIGHT_DONE), swaps in code_fix/, checks batch size doesn't change
# embeddings (2k Random at batch 1 vs the overnight batch-4 cache), runs the 4k jobs, re-runs metrics.
# Run inside tmux:  tmux new -d -s fix 'bash /localdata/ywjong/longembed/rerun_e5rope4k.sh'
ROOT=/localdata/ywjong/longembed
LOG=$ROOT/logs/rerun_e5rope4k.log
exec >> $LOG 2>&1
export HF_HOME=/localdata/ywjong/hf HF_HUB_OFFLINE=1 CHUNKING_MODE=no_chunk TOKENIZERS_PARALLELISM=false
PY=$ROOT/.venv-le/bin/python
echo "[$(date)] waiting for NIGHT_DONE"
until grep -q NIGHT_DONE $ROOT/logs/night.log; do sleep 60; done
echo "[$(date)] night run finished"

# swap in the fix (keep the overnight code as code_v1 for the record)
[ -d $ROOT/code_v1 ] || cp -a $ROOT/code $ROOT/code_v1
cp $ROOT/code_fix/{common,run_job,launch}.py $ROOT/code/
cd $ROOT/code

# least-used GPU, must have < 1 GB in use
read GPU MB < <(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | sort -t, -k2 -n | head -1 | tr -d ,)
if [ "$MB" -ge 1000 ]; then echo "ABORT: no free GPU (best GPU $GPU uses $MB MB)"; exit 1; fi
export CUDA_VISIBLE_DEVICES=$GPU
echo "[$(date)] using GPU $GPU"

# 1) batch-invariance check: 2k Random at batch 1 into a scratch cache, compare to overnight batch-4 embeddings
for T in passkey needle; do
  LE_CACHE=$ROOT/cache_bcheck LE_BATCH=1 $PY run_job.py --model e5rope_se --task $T --len 2048 --conds Random || { echo "ABORT: check run failed"; exit 1; }
done
$PY - <<'PY'
import numpy as np, json
R = "/localdata/ywjong/longembed"
for t in ["passkey", "needle"]:
    a = f"{R}/cache/e5rope_se/{t}/2048/Random"; b = f"{R}/cache_bcheck/e5rope_se/{t}/2048/Random"
    for k in ["docs", "queries"]:
        x, y = np.load(f"{a}.{k}.npy"), np.load(f"{b}.{k}.npy")
        print(f"BCHECK {t} {k}: min cos = {(x * y).sum(1).min():.6f}")
    print(f"BCHECK {t} acc1 batch4 = {json.load(open(a + '.done.json'))['acc1']}  batch1 = {json.load(open(b + '.done.json'))['acc1']}")
PY

# 2) the real jobs (all six conditions each)
for T in passkey needle; do
  echo "[$(date)] start e5rope_se $T 4096"
  $PY run_job.py --model e5rope_se --task $T --len 4096 --conds Random,P0,P25,P50,P75,P100 \
    >> "$ROOT/logs/jobs/e5rope_se.$T.4096.rerun.log" 2>&1
  echo "[$(date)] end e5rope_se $T 4096 rc=$?"
done
grep -h '^DONE' $ROOT/logs/jobs/e5rope_se.*.4096.rerun.log | cut -c1-200

# 3) metrics again, now including E5-RoPE 4k
$PY metrics.py > $ROOT/logs/metrics_after_fix.log 2>&1; echo "metrics rc=$?"
echo "[$(date)] RERUN_DONE"
