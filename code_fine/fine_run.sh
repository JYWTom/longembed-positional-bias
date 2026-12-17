#!/bin/bash
# Fine-grid exploratory run on ugcpu1 (2026-12-17). Run inside tmux session "fine".
#  1. rebuild .venv-le from the saved package list   2. fetch the two 110M models
#  3. environment check: re-embed two original conditions and compare with the November cache
#  4. build fine-grid conditions (CPU)   5. embed on 2 free GPUs (no GPU holders)   6. FINE_DONE
# Quota guard: stop if /localdata usage exceeds GUARD_GB (quota is 100 GB).
ROOT=/localdata/ywjong/longembed
FINE=$ROOT/code_fine
LOG=$ROOT/logs_fine/fine.log
mkdir -p $ROOT/logs_fine/jobs
exec >> $LOG 2>&1
set -o pipefail
GUARD_GB=96
export UV_CACHE_DIR=/localdata/ywjong/.uvcache UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/localdata/ywjong/.uvpython
export HF_HOME=/localdata/ywjong/hf HF_HUB_ENABLE_HF_TRANSFER=1 CHUNKING_MODE=no_chunk TOKENIZERS_PARALLELISM=false
UV=~/.local/bin/uv
PY=$ROOT/.venv-le/bin/python

used_gb() { quota 2>/dev/null | awk '/nvme1n1p1/ {gsub(/\*/,"",$2); printf "%d", $2/1048576}'; }   # KB blocks -> GB
guard() { u=$(used_gb); echo "[$(date +%T)] quota used ${u} GB ($1)"; if [ "${u:-0}" -ge $GUARD_GB ]; then echo "ABORT: quota guard ${GUARD_GB} GB"; $UV cache clean -q; exit 3; fi; }
step() { echo; echo "[$(date)] === $*"; }

step "1. venv"; guard start
if [ ! -x $PY ]; then
  $UV venv -q --python 3.10 $ROOT/.venv-le || exit 1
  grep -v '^#' $ROOT/env_lists/venv-le.txt > /tmp/ywjong_venv_le_req.txt
  $UV pip install -q --python $PY -r /tmp/ywjong_venv_le_req.txt \
      --extra-index-url https://download.pytorch.org/whl/cu118 --index-strategy unsafe-best-match || {
    echo "exact list failed; falling back to setup_le.sh package set"
    $UV pip install -q --python $PY torch==2.0.1 --index-url https://download.pytorch.org/whl/cu118 || exit 1
    $UV pip install -q --python $PY xformers==0.0.22 transformers==4.38.2 accelerate==0.25.0 numpy==1.23.5 mteb==1.6.23 \
        datasets==2.16.0 huggingface_hub==0.20.1 sentencepiece protobuf scipy==1.12.0 tqdm hf_transfer pyyaml einops || exit 1
    $UV pip install -q --python $PY "https://github.com/Dao-AILab/flash-attention/releases/download/v2.4.2/flash_attn-2.4.2+cu118torch2.0cxx11abiFALSE-cp310-cp310-linux_x86_64.whl" || exit 1
  }
  rm -f /tmp/ywjong_venv_le_req.txt
  $UV cache clean -q
fi
$PY -c "import torch,transformers,xformers,flash_attn;print(torch.__version__,transformers.__version__,xformers.__version__,flash_attn.__version__,torch.cuda.is_available())" || exit 1
du -sh $ROOT/.venv-le; guard venv

step "2. models"
for m in dwzhu/e5-base-4k dwzhu/e5rope-base; do
  $ROOT/.venv-le/bin/huggingface-cli download $m --quiet || exit 1
done
du -sh $HF_HOME; guard models

step "3. environment check vs November cache"
cd $FINE
LE_BUILT=$ROOT/data/built LE_CACHE=$ROOT/cache_envcheck CUDA_VISIBLE_DEVICES=$GPU_A $PY run_job.py --model e5base4k --task needle --len 2048 --conds P50 || exit 1
LE_BUILT=$ROOT/data/built LE_CACHE=$ROOT/cache_envcheck CUDA_VISIBLE_DEVICES=$GPU_A $PY run_job.py --model e5rope_se --task needle --len 4096 --conds P50,Random || exit 1
$PY - <<'EOF' || exit 1
import json, numpy as np
R = "/localdata/ywjong/longembed"
ok = True
for m, L, c in [("e5base4k", 2048, "P50"), ("e5rope_se", 4096, "P50"), ("e5rope_se", 4096, "Random")]:
    a = np.load(f"{R}/cache/{m}/needle/{L}/{c}.docs.npy"); b = np.load(f"{R}/cache_envcheck/{m}/needle/{L}/{c}.docs.npy")
    cos = (a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
    ra = [json.loads(l)["top1"] for l in open(f"{R}/cache/{m}/needle/{L}/{c}.results.jsonl")]
    rb = [json.loads(l)["top1"] for l in open(f"{R}/cache_envcheck/{m}/needle/{L}/{c}.results.jsonl")]
    same = sum(x == y for x, y in zip(ra, rb))
    print(f"ENVCHECK {m} needle {L} {c}: min cos {cos.min():.6f}, identical top-1 {same}/{len(ra)}")
    ok &= cos.min() > 0.9999 and same == len(ra)
print("ENVCHECK_PASS" if ok else "ENVCHECK_FAIL")
EOF
grep -q ENVCHECK_PASS $LOG || { echo "ABORT: environment does not reproduce November embeddings"; exit 4; }

step "4. build fine-grid conditions"
$PY build_positions.py --models e5base4k,e5rope_se --lens 1024,2048,4096 > $ROOT/logs_fine/build_fine.log 2>&1
rc=$?; tail -n 2 $ROOT/logs_fine/build_fine.log; [ $rc -eq 0 ] || { echo "ABORT: build rc=$rc"; exit 5; }
du -sh $ROOT/data/built_fine; guard build

step "5. embed (one stream per model, GPUs $GPU_A and $GPU_B)"
run_model() {  # model gpu
  for task in passkey needle; do for L in 1024 2048 4096; do
    conds=$($PY -c "from common import conds_for; print(','.join(conds_for('$1', $L)))")
    t0=$(date +%s)
    CUDA_VISIBLE_DEVICES=$2 nice -n 10 $PY run_job.py --model $1 --task $task --len $L --conds $conds > $ROOT/logs_fine/jobs/$1.$task.$L.log 2>&1
    echo "[$(date +%T)] $1 $task $L rc=$? $(( $(date +%s) - t0 ))s gpu=$2"
  done; done
}
run_model e5base4k $GPU_A & run_model e5rope_se $GPU_B & wait
du -sh $ROOT/cache_fine; guard embed

step "6. done"
echo "FINE_DONE"
