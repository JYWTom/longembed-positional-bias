Acc@1 (%) on the untouched released documents (Random condition), binned by where the dataset put the target (% of model tokens). Lengths 512–4k (110M models) and 512–16k (E5-Mistral). n in parentheses.

| model | task | 0–10 | 10–40 | 40–60 | 60–90 | 90–100 |
|---|---|---|---|---|---|---|
| E5-Base + Tuning (4k) | needle | 91.7 (24) | 67.2 (61) | 44.4 (36) | 44.6 (56) | 47.8 (23) |
| E5-RoPE + SelfExtend (4k) | needle | 100.0 (24) | 85.2 (61) | 58.3 (36) | 66.1 (56) | 43.5 (23) |
| E5-Mistral + NTK (32k) | needle | 87.0 (23) | 66.0 (100) | 71.7 (53) | 61.5 (96) | 82.1 (28) |
| E5-Base + Tuning (4k) | passkey | 100.0 (23) | 93.8 (65) | 94.9 (39) | 87.3 (55) | 88.9 (18) |
| E5-RoPE + SelfExtend (4k) | passkey | 100.0 (23) | 100.0 (65) | 100.0 (39) | 100.0 (55) | 100.0 (18) |
| E5-Mistral + NTK (32k) | passkey | 87.5 (32) | 96.1 (102) | 96.1 (51) | 97.7 (87) | 89.3 (28) |
