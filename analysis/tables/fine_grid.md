Gold-moved Acc@1 (%) on the fine grid; edge = P0 − P10 with 95% paired bootstrap CI.

| model | task | len | P0 | P2 | P5 | P10 | P25 | P50 | P75 | P90 | P95 | P98 | P100 | edge P0−P10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E5-Base + Tuning (4k) | needle | 1024 | 100 | 76 | 94 | 72 | 66 | 62 | 58 | 46 | 46 | 32 | 30 | 28 [16, 40] |
| E5-Base + Tuning (4k) | needle | 2048 | 100 | 76 | 60 | 40 | 60 | 28 | 20 | 24 | 10 | 48 | 20 | 60 [46, 74] |
| E5-Base + Tuning (4k) | needle | 4096 | 100 | 100 | 28 | 56 | 24 | 52 | 40 | 24 | 10 | 8 | 8 | 44 [30, 58] |
| E5-Base + Tuning (4k) | passkey | 1024 | 100 | 100 | 100 | 94 | 92 | 94 | 96 | 82 | 90 | 94 | 92 | 6 [0, 14] |
| E5-Base + Tuning (4k) | passkey | 2048 | 100 | 100 | 98 | 96 | 100 | 94 | 96 | 90 | 86 | 78 | 56 | 4 [0, 10] |
| E5-Base + Tuning (4k) | passkey | 4096 | 100 | 100 | 94 | 100 | 96 | 84 | 70 | 72 | 84 | 84 | 74 | 0 [0, 0] |
| E5-RoPE + SelfExtend (4k) | needle | 1024 | 100 | 100 | 100 | 100 | 88 | 82 | 74 | 80 | 62 | 66 | 26 | 0 [0, 0] |
| E5-RoPE + SelfExtend (4k) | needle | 2048 | 100 | 96 | 94 | 94 | 80 | 78 | 64 | 42 | 44 | 42 | 16 | 6 [0, 14] |
| E5-RoPE + SelfExtend (4k) | needle | 4096 | 100 | 90 | 84 | 86 | 78 | 50 | 46 | 26 | 16 | 32 | 26 | 14 [6, 24] |
| E5-RoPE + SelfExtend (4k) | passkey | 1024 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 [0, 0] |
| E5-RoPE + SelfExtend (4k) | passkey | 2048 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 [0, 0] |
| E5-RoPE + SelfExtend (4k) | passkey | 4096 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 94 | 84 | 84 | 88 | 0 [0, 0] |

Shared positions reproduce the November per-query results: 60/60 conditions identical.
