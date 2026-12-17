"""Shared config for the positional-bias experiment (frozen spec v1, see NextSteps.md)."""
import os, json

ROOT = os.environ.get("LE_ROOT", "/localdata/ywjong/longembed")
DATA = f"{ROOT}/data/LongEmbed"          # released passkey/needle jsonl
BUILT = f"{ROOT}/data/built"             # per-model built documents
CACHE = os.environ.get("LE_CACHE", f"{ROOT}/cache")  # embeddings + per-query results
LOGS = f"{ROOT}/logs"
LONGEMBED_SRC = f"{ROOT}/LongEmbed/src"  # authors' code, used unchanged for model behaviour

TASKS = ["passkey", "needle"]
ALL_LENS = [256, 512, 1024, 2048, 4096, 8192, 16384, 32768]
POS = {"P0": 0.0, "P25": 0.25, "P50": 0.5, "P75": 0.75, "P100": 1.0}
DEV_LEN = 512  # position conditions at 512 are the dev set (debugging only, not analysed)

# Model settings copied from LongEmbed scripts/run_long_embed.sh + README
MODELS = {
    "e5base4k": dict(
        path="dwzhu/e5-base-4k", max_len=4096, gpus=1, batch=8,
        args=["--use_fp16", "--use_xformers", "--pos_mode", "interpolate", "--encode_max_length", "4096"],
        pos_lens=[1024, 2048, 4096],
    ),
    "e5rope_se": dict(
        path="dwzhu/e5rope-base", max_len=4096, gpus=1, batch=4,
        batch_by_len={4096: 1, 8192: 1, 16384: 1, 32768: 1},   # docs truncated to 4096; SelfExtend OOMs at batch 4 on 12 GB (2026-11-13)
        args=["--use_fp16", "--use_self_extend", "--group_size_1", "9", "--group_size_2", "64",
              "--encode_max_length", "4096"],
        pos_lens=[1024, 2048, 4096],
    ),
    "mistral_ntk": dict(
        path="intfloat/e5-mistral-7b-instruct", max_len=32768, gpus=2, batch=1, shard=True,
        args=["--use_fp16", "--use_xformers", "--encode_max_length", "32768", "--rope_theta", "100000"],
        pos_lens=[1024, 2048, 4096, 8192, 16384],
    ),
}

# Paper Table 2 (Acc@1 / nDCG@1, averaged over the 8 lengths) for the Random reproduction gate
PAPER_AVG = {
    ("e5base4k", "passkey"): 67.3, ("e5base4k", "needle"): 41.5,
    ("e5rope_se", "passkey"): 73.5, ("e5rope_se", "needle"): 53.5,
    ("mistral_ntk", "passkey"): 93.8, ("mistral_ntk", "needle"): 66.8,
}


def conds_for(model, length):
    """Conditions built/evaluated for (model, length)."""
    c = ["Random"]
    if length in MODELS[model]["pos_lens"] or length == DEV_LEN:
        c += list(POS)
    return c


def read_jsonl(p):
    with open(p) as f:
        return [json.loads(l) for l in f]


def write_jsonl(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, p)


def load_split(task, length):
    """Released corpus/queries/qrels for one (task, length)."""
    corpus = [r for r in read_jsonl(f"{DATA}/{task}/corpus.jsonl") if r["context_length"] == length]
    queries = [r for r in read_jsonl(f"{DATA}/{task}/queries.jsonl") if r["context_length"] == length]
    qrels = {r["qid"]: r["doc_id"] for r in read_jsonl(f"{DATA}/{task}/qrels.jsonl") if r["context_length"] == length}
    return corpus, queries, qrels
