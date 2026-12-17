Embedding time per condition (100 docs + 50 queries), ugcpu1 RTX 3080 Ti, fp16, from .done.json.

| model | length | s / condition (median) | peak GB per GPU (max) | GPUs |
|---|---|---|---|---|
| E5-Base + Tuning (4k) | 256 | 0.5 | 0.3 | 1 |
| E5-Base + Tuning (4k) | 512 | 0.5 | 0.3 | 1 |
| E5-Base + Tuning (4k) | 1024 | 0.7 | 0.4 | 1 |
| E5-Base + Tuning (4k) | 2048 | 1.4 | 0.6 | 1 |
| E5-Base + Tuning (4k) | 4096 | 3.4 | 1.0 | 1 |
| E5-Base + Tuning (4k) | 8192 | 4.6 | 1.0 | 1 |
| E5-Base + Tuning (4k) | 16384 | 6.3 | 1.0 | 1 |
| E5-Base + Tuning (4k) | 32768 | 9.9 | 1.0 | 1 |
| E5-RoPE + SelfExtend (4k) | 256 | 0.6 | 0.2 | 1 |
| E5-RoPE + SelfExtend (4k) | 512 | 0.5 | 0.3 | 1 |
| E5-RoPE + SelfExtend (4k) | 1024 | 2.3 | 1.0 | 1 |
| E5-RoPE + SelfExtend (4k) | 2048 | 7.5 | 3.2 | 1 |
| E5-RoPE + SelfExtend (4k) | 4096 | 27.0 | 3.2 | 1 |
| E5-RoPE + SelfExtend (4k) | 8192 | 30.5 | 3.5 | 1 |
| E5-RoPE + SelfExtend (4k) | 16384 | 32.0 | 3.5 | 1 |
| E5-RoPE + SelfExtend (4k) | 32768 | 35.3 | 3.5 | 1 |
| E5-Mistral + NTK (32k) | 256 | 10.3 | 7.4 | 3 |
| E5-Mistral + NTK (32k) | 512 | 15.0 | 7.4 | 2 |
| E5-Mistral + NTK (32k) | 1024 | 26.6 | 7.4 | 2 |
| E5-Mistral + NTK (32k) | 2048 | 52.4 | 7.4 | 2 |
| E5-Mistral + NTK (32k) | 4096 | 101.7 | 7.6 | 2 |
| E5-Mistral + NTK (32k) | 8192 | 208.7 | 8.0 | 2 |
| E5-Mistral + NTK (32k) | 16384 | 473.3 | 8.9 | 2 |
| E5-Mistral + NTK (32k) | 32768 | 1139.7 | 8.4 | 3 |

Total embedding time over all 188 cached conditions: 3.78 GPU-group hours (excl. model loading).
