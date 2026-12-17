#!/bin/bash
cd /localdata/ywjong/longembed
exec > logs/setup_le.log 2>&1
set -ex
export UV_CACHE_DIR=/localdata/ywjong/.uvcache UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/localdata/ywjong/.uvpython
UV=~/.local/bin/uv
[ -d LongEmbed ] || git clone -q https://github.com/dwzhu-pku/LongEmbed
$UV venv -q --python 3.10 .venv-le
PY=.venv-le/bin/python
$UV pip install -q --python $PY torch==2.0.1 --index-url https://download.pytorch.org/whl/cu118
$UV pip install -q --python $PY xformers==0.0.22 transformers==4.38.2 accelerate==0.25.0 numpy==1.23.5 mteb==1.6.23 datasets==2.16.0 huggingface_hub==0.20.1 sentencepiece protobuf scipy==1.12.0 tqdm hf_transfer pyyaml
$UV pip install -q --python $PY "https://github.com/Dao-AILab/flash-attention/releases/download/v2.4.2/flash_attn-2.4.2+cu118torch2.0cxx11abiFALSE-cp310-cp310-linux_x86_64.whl"
$UV cache clean -q
export HF_HOME=/localdata/ywjong/hf HF_HUB_ENABLE_HF_TRANSFER=1
.venv-le/bin/huggingface-cli download dwzhu/e5rope-base --quiet
.venv-le/bin/huggingface-cli download dwzhu/LongEmbed --repo-type dataset --include "passkey/*" "needle/*" --local-dir data/LongEmbed --quiet
$PY -c "import torch,transformers,xformers,flash_attn;print(torch.__version__,transformers.__version__,xformers.__version__,flash_attn.__version__,torch.cuda.is_available())"
du -sh .venv-le data /localdata/ywjong/hf; quota -s | tail -1
echo SETUP_DONE
