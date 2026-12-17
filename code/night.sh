#!/bin/bash
# Overnight run: wait until local midnight (HKT), then launch all jobs on ugcpu1 GPUs, then compute metrics.
# Started inside tmux (session "night") so SSH drops don't kill it.
ROOT=/localdata/ywjong/longembed
cd $ROOT/code
exec >> $ROOT/logs/night.log 2>&1
export HF_HOME=/localdata/ywjong/hf HF_HUB_OFFLINE=1 CHUNKING_MODE=no_chunk
PY=$ROOT/.venv-le/bin/python
target=$(date -d 'tomorrow 00:00' +%s)
echo "[$(date)] waiting until $(date -d @$target)"
sleep $(( target - $(date +%s) ))
echo "[$(date)] start"
# Gate: build must have finished with zero retention failures (frozen inputs)
if ! grep -q "RETENTION_FAILURES 0" $ROOT/logs/build_all.log || ! grep -q "EXIT=0" $ROOT/logs/build_all.log; then
  echo "[$(date)] ABORT: build_all.log does not show a clean build"; exit 1
fi
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader
$PY launch.py --gpus 0,1,2,3,4,5 --deadline 08:30   # no new jobs after 08:30; metrics run on whatever finished
$PY metrics.py
echo "[$(date)] NIGHT_DONE"
