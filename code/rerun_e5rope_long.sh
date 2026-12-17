#!/bin/bash
# E5-RoPE + SelfExtend Random at 8k/16k/32k (failed overnight, same OOM -> shard chain). One job per free GPU.
ROOT=/localdata/ywjong/longembed
exec >> $ROOT/logs/rerun_e5rope_long.log 2>&1
export HF_HOME=/localdata/ywjong/hf HF_HUB_OFFLINE=1 CHUNKING_MODE=no_chunk TOKENIZERS_PARALLELISM=false
PY=$ROOT/.venv-le/bin/python; cd $ROOT/code
JOBS=(passkey:8192 needle:8192 passkey:16384 needle:16384 passkey:32768 needle:32768)
GPUS=(1 2 3 4 5 1)
for k in 0 1 2 3 4; do
  IFS=: read T L <<< "${JOBS[$k]}"
  CUDA_VISIBLE_DEVICES=${GPUS[$k]} $PY run_job.py --model e5rope_se --task $T --len $L --conds Random \
    >> $ROOT/logs/jobs/e5rope_se.$T.$L.Random.rerun.log 2>&1 &
done
wait
CUDA_VISIBLE_DEVICES=1 $PY run_job.py --model e5rope_se --task needle --len 32768 --conds Random \
  >> $ROOT/logs/jobs/e5rope_se.needle.32768.Random.rerun.log 2>&1
grep -h '^DONE' $ROOT/logs/jobs/e5rope_se.*.Random.rerun.log | cut -c1-120
echo "[$(date)] waiting for the 4k re-run (RERUN_DONE)"
until grep -q RERUN_DONE $ROOT/logs/rerun_e5rope4k.log; do sleep 15; done
$PY metrics.py > $ROOT/logs/metrics_after_fix2.log 2>&1; echo "metrics rc=$?"
echo "[$(date)] LONG_DONE"
