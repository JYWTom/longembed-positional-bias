#!/bin/bash
# Determinism check: re-run dev jobs on different GPUs, compare per-query top-1 with the original run.
cd /localdata/ywjong/longembed/code
PY=/localdata/ywjong/longembed/.venv-le/bin/python
C=/localdata/ywjong/longembed/cache
for spec in "e5base4k needle 4" "mistral_ntk needle 0,1"; do
  set -- $spec; d=$C/$1/$2/512
  cp $d/P50.results.jsonl /tmp/ywjong_orig.jsonl; mv $d/P50.done.json $d/P50.done.json.orig
  CUDA_VISIBLE_DEVICES=$3 $PY run_job.py --model $1 --task $2 --len 512 --conds P50 > /dev/null 2>&1
  if cmp -s <(cut -d, -f1-3 /tmp/ywjong_orig.jsonl) <(cut -d, -f1-3 $d/P50.results.jsonl); then r=IDENTICAL; else r=DIFFERENT; fi
  echo "$1 $2 P50 orig_gpus=$(grep -o '"gpus": "[0-9,]*"' $d/P50.done.json.orig) new_gpus=$3 top1=$r"
  rm -f $d/P50.done.json.orig /tmp/ywjong_orig.jsonl
done
