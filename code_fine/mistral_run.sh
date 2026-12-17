#!/bin/bash
# E5-Mistral fine-grid extension (2026-12-18), run in tmux "mistral" on ugcpu1 after /localdata was cleaned.
#  1. weights (safetensors only)  2. build Mistral fine-grid conditions (CPU)
#  3. reuse November Random/P0/P25/P50/P75/P100 embeddings (run_job skips them if the built input hash matches)
#  4. environment check: re-embed needle 1k P50 and compare with the November cache
#  5. new positions P2,P5,P10,P90,P95,P98 at 1k-16k on two GPU pairs, longest jobs first  6. MISTRAL_DONE
ROOT=/localdata/ywjong/longembed
FINE=$ROOT/code_fine
LOG=$ROOT/logs_fine/mistral.log
exec >> $LOG 2>&1
GUARD_GB=96
export HF_HOME=/localdata/ywjong/hf HF_HUB_ENABLE_HF_TRANSFER=1 CHUNKING_MODE=no_chunk TOKENIZERS_PARALLELISM=false
PY=$ROOT/.venv-le/bin/python
PAIR_A=${PAIR_A:-3,4}; PAIR_B=${PAIR_B:-1,5}
used_gb() { quota 2>/dev/null | awk '/nvme1n1p1/ {gsub(/\*/,"",$2); printf "%d", $2/1048576}'; }
guard() { u=$(used_gb); echo "[$(date +%T)] quota used ${u} GB ($1)"; [ "${u:-0}" -ge $GUARD_GB ] && { echo "ABORT: quota guard"; exit 3; }; }
step() { echo; echo "[$(date)] === $*"; }
cd $FINE

step "1. weights"; guard start
$ROOT/.venv-le/bin/huggingface-cli download intfloat/e5-mistral-7b-instruct --quiet \
  --include "*.json" "*.safetensors" "tokenizer*" "*.model" "*.txt" || exit 1
du -sh $HF_HOME; guard weights

step "2. build"
$PY build_positions.py --models mistral_ntk --lens 1024,2048,4096,8192,16384 > $ROOT/logs_fine/build_mistral.log 2>&1
rc=$?; tail -n 2 $ROOT/logs_fine/build_mistral.log; [ $rc -eq 0 ] || { echo "ABORT: build rc=$rc"; exit 5; }

step "3. reuse November embeddings for shared conditions"
for t in passkey needle; do for L in 1024 2048 4096 8192 16384; do
  mkdir -p $ROOT/cache_fine/mistral_ntk/$t/$L
  for c in Random P0 P25 P50 P75 P100; do
    a=$ROOT/data/built/mistral_ntk/$t/$L/$c.jsonl; b=$ROOT/data/built_fine/mistral_ntk/$t/$L/$c.jsonl
    if cmp -s $a $b; then cp -n $ROOT/cache/mistral_ntk/$t/$L/$c.* $ROOT/cache_fine/mistral_ntk/$t/$L/;
    else echo "built input differs for $t $L $c: will re-embed"; fi
  done
done; done

step "4. environment check"
LE_BUILT=$ROOT/data/built LE_CACHE=$ROOT/cache_envcheck CUDA_VISIBLE_DEVICES=$PAIR_A $PY run_job.py --model mistral_ntk --task needle --len 1024 --conds P50 || exit 1
$PY - <<'EOF' || exit 1
import json, numpy as np
R = "/localdata/ywjong/longembed"
a = np.load(f"{R}/cache/mistral_ntk/needle/1024/P50.docs.npy"); b = np.load(f"{R}/cache_envcheck/mistral_ntk/needle/1024/P50.docs.npy")
cos = (a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
ra = [json.loads(l)["top1"] for l in open(f"{R}/cache/mistral_ntk/needle/1024/P50.results.jsonl")]
rb = [json.loads(l)["top1"] for l in open(f"{R}/cache_envcheck/mistral_ntk/needle/1024/P50.results.jsonl")]
same = sum(x == y for x, y in zip(ra, rb))
print(f"ENVCHECK mistral_ntk needle 1024 P50: min cos {cos.min():.6f}, identical top-1 {same}/{len(ra)}")
print("ENVCHECK_PASS" if cos.min() > 0.999 and same == len(ra) else "ENVCHECK_FAIL")
EOF
tail -n 3 $LOG | grep -q ENVCHECK_PASS || { echo "ABORT: Mistral env check failed"; exit 4; }

step "5. embed new positions on pairs $PAIR_A and $PAIR_B"
# greedy split by cost (16k > 8k > ...), alternating so both pairs get similar work
jobs=(); for L in 16384 8192 4096 2048 1024; do for t in needle passkey; do for c in P2 P5 P10 P90 P95 P98; do jobs+=("$t $L $c"); done; done; done
run_list() {  # pair, jobs...
  pair=$1; shift
  for j in "$@"; do set -- $j
    t0=$(date +%s)
    CUDA_VISIBLE_DEVICES=$pair nice -n 10 $PY run_job.py --model mistral_ntk --task $1 --len $2 --conds $3 > $ROOT/logs_fine/jobs/mistral_ntk.$1.$2.$3.log 2>&1
    echo "[$(date +%T)] mistral_ntk $1 $2 $3 rc=$? $(( $(date +%s) - t0 ))s gpus=$pair"
  done
}
A=(); B=(); for i in "${!jobs[@]}"; do if (( i % 2 == 0 )); then A+=("${jobs[$i]}"); else B+=("${jobs[$i]}"); fi; done
run_list $PAIR_A "${A[@]}" & run_list $PAIR_B "${B[@]}" & wait
du -sh $ROOT/cache_fine; guard embed

step "6. done"; echo "MISTRAL_DONE"
