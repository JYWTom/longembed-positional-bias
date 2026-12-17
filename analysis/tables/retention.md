| model | conditions checked | docs | target retained | max truncated tokens | position error (max |frac−p|) |
|---|---|---|---|---|---|
| E5-Base + Tuning (4k) | 30 | 3000 | 3000 | 0 | 0.0111 |
| E5-RoPE + SelfExtend (4k) | 30 | 3000 | 3000 | 0 | 0.0111 |
| E5-Mistral + NTK (32k) | 50 | 5000 | 5000 | 0 | 0.0074 |

Random (released docs, untouched): target retained per length

| model | task | 256 | 512 | 1024 | 2048 | 4096 | 8192 | 16384 | 32768 |
|---|---|---|---|---|---|---|---|---|---|
| E5-Base + Tuning (4k) | passkey | 100 | 100 | 100 | 100 | 100 | 55 | 26 | 10 |
| E5-Base + Tuning (4k) | needle | 100 | 100 | 100 | 100 | 100 | 44 | 27 | 9 |
| E5-RoPE + SelfExtend (4k) | passkey | 100 | 100 | 100 | 100 | 100 | 55 | 26 | 10 |
| E5-RoPE + SelfExtend (4k) | needle | 100 | 100 | 100 | 100 | 100 | 44 | 27 | 9 |
| E5-Mistral + NTK (32k) | passkey | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| E5-Mistral + NTK (32k) | needle | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
