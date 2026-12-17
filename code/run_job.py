"""Embed + score one job: (model, task, length, conditions) on the GPUs in CUDA_VISIBLE_DEVICES.

Model behaviour comes from the authors' LongEmbed code (encoder_model.RetrievalModel, utils, model_utils),
unchanged except: E5-Mistral is sharded across GPUs with device_map (12 GB cards) instead of DataParallel.
Writes CACHE/{model}/{task}/{len}/{cond}.{docs,queries}.npy, .results.jsonl, .done.json (idempotent).
"""
import argparse, hashlib, json, os, sys, time
import numpy as np
from common import MODELS, BUILT, CACHE, LONGEMBED_SRC, load_split, read_jsonl, write_jsonl

sys.path.insert(0, LONGEMBED_SRC)
import torch
import torch.nn.functional as F
from transformers import AutoConfig, AutoModel, AutoTokenizer
from utils import get_args, create_batch_dict, pool, move_to_cuda   # noqa: E402  (LongEmbed)
from encoder_model import RetrievalModel, get_position_ids          # noqa: E402
from model_utils import replace_with_xformers, use_self_extend      # noqa: E402


def register_e5rope():
    try:
        from configuration_e5rope import E5RopeConfig
        from modeling_e5rope import E5RopeModel
        AutoConfig.register("e5rope", E5RopeConfig)
        AutoModel.register(E5RopeConfig, E5RopeModel)
    except Exception as e:  # already registered or provided by the hub repo
        print("e5rope register:", e)


class Encoder(RetrievalModel):
    """Same as RetrievalModel.__init__/_do_encode, plus optional multi-GPU sharding."""

    def __init__(self, args, shard):
        self.args = args
        self.model_name_or_path = args.model_name_or_path
        config = AutoConfig.from_pretrained(args.model_name_or_path, trust_remote_code=True)
        if config.model_type in ["mistral", "e5rope"]:
            config.rope_theta = args.rope_theta
            if config.model_type == "mistral":
                config._attn_implementation = "flash_attention_2"
                config.use_cache = False
                config.sliding_window = None
        kw = {}
        if shard:
            n = torch.cuda.device_count()
            kw = dict(device_map="auto", max_memory={i: "10GiB" for i in range(n)})
        self.encoder = AutoModel.from_pretrained(
            args.model_name_or_path, torch_dtype=torch.float16 if args.use_fp16 else torch.float32,
            config=config, trust_remote_code=True, **kw)
        self.tokenizer = AutoTokenizer.from_pretrained(args.model_name_or_path)
        self.encode_max_length = args.encode_max_length or self.encoder.config.max_position_embeddings
        self.pos_mode, self.prompt = args.pos_mode, args.prompt
        self.prefix_type, self.pool_type = args.prefix_type, args.pool_type
        self.gpu_count = 1
        self.l2_norm = not args.no_l2_norm
        self.shard = shard
        if args.use_xformers:
            replace_with_xformers()
        if args.use_self_extend:
            use_self_extend(args, self.encoder)
        if hasattr(self.encoder, "embeddings") and hasattr(self.encoder.embeddings, "token_type_ids"):
            self.encoder.embeddings.register_buffer(
                "token_type_ids", torch.zeros([1, self.encode_max_length], dtype=torch.long), persistent=False)
        if not shard:
            self.encoder.cuda()
        self.encoder.eval()
        self.tokenizer.padding_side = "right"

    @torch.no_grad()
    def _do_encode(self, input_texts, batch_size):
        out = []
        for i in range(0, len(input_texts), batch_size):
            bd = create_batch_dict(self.tokenizer, input_texts[i:i + batch_size],
                                   always_add_eos=(self.pool_type == "last"), max_length=self.encode_max_length)
            if self.pos_mode != "original":
                mp = 4096 if "mistral" in self.encoder.config.model_type else 512
                bd["position_ids"] = get_position_ids(bd["input_ids"], mode=self.pos_mode,
                                                      max_original_positions=mp,
                                                      encode_max_length=self.encode_max_length)
            bd = move_to_cuda(bd)
            with torch.cuda.amp.autocast():
                h = self.encoder(**bd).last_hidden_state
                e = pool(h, bd["attention_mask"].to(h.device), self.pool_type)
                if self.l2_norm:
                    e = F.normalize(e, p=2, dim=-1)
            out.append(e.float().cpu().numpy())
        emb = np.concatenate(out)
        assert not np.isnan(emb).any(), "nan in embeddings"
        return emb


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--len", type=int, required=True)
    ap.add_argument("--conds", required=True)
    a = ap.parse_args()
    cfg = MODELS[a.model]
    out_dir = f"{CACHE}/{a.model}/{a.task}/{a.len}"
    todo = []
    for c in a.conds.split(","):
        inp = f"{BUILT}/{a.model}/{a.task}/{a.len}/{c}.jsonl"
        done = f"{out_dir}/{c}.done.json"
        if os.path.exists(done) and json.load(open(done)).get("input_sha") == sha(inp):
            print("skip (done)", c); continue
        todo.append((c, inp, done))
    if not todo:
        return
    flag = os.environ.get("LE_TEST_OOM_FLAG")   # test hook: simulate one OOM (launcher retry test)
    if flag and os.path.exists(flag):
        os.remove(flag)
        raise RuntimeError("CUDA out of memory (simulated by LE_TEST_OOM_FLAG)")
    if "e5rope" in cfg["path"]:
        register_e5rope()
    args = get_args(["--model_name_or_path", cfg["path"]] + cfg["args"])
    shard = cfg.get("shard", False) and torch.cuda.device_count() > 1   # E5RopeModel has no device_map support
    batch = int(os.environ.get("LE_BATCH") or cfg.get("batch_by_len", {}).get(a.len, cfg["batch"]))
    t0 = time.time()
    model = Encoder(args, shard)
    load_s = time.time() - t0
    _, queries, qrels = load_split(a.task, a.len)
    qids = [q["qid"] for q in queries]
    os.makedirs(out_dir, exist_ok=True)
    for c, inp, done in todo:
        for i in range(torch.cuda.device_count()):
            torch.cuda.reset_peak_memory_stats(i)
        t = time.time()
        docs = read_jsonl(inp)
        dids = [d["doc_id"] for d in docs]
        D = model.encode_corpus([{"text": d["text"]} for d in docs], batch_size=batch)
        Q = model.encode_queries([q["text"] for q in queries], batch_size=batch)
        S = Q @ D.T
        order = np.argsort(-S, axis=1)
        res = []
        for qi, q in enumerate(qids):
            gold = qrels[q]
            rank = int(np.where(np.array(dids)[order[qi]] == gold)[0][0]) + 1
            res.append(dict(qid=q, gold=gold, top1=dids[order[qi][0]], correct=int(rank == 1), gold_rank=rank))
        np.save(f"{out_dir}/{c}.docs.npy", D); np.save(f"{out_dir}/{c}.queries.npy", Q)
        write_jsonl(f"{out_dir}/{c}.results.jsonl", res)
        meta = dict(model=a.model, task=a.task, len=a.len, cond=c, input_sha=sha(inp),
                    acc1=sum(r["correct"] for r in res) / len(res), n_queries=len(res), n_docs=len(dids),
                    batch=batch, seconds=round(time.time() - t, 1), load_seconds=round(load_s, 1),
                    gpus=os.environ.get("CUDA_VISIBLE_DEVICES"),
                    gpu_names=[torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())],
                    peak_gb=[round(torch.cuda.max_memory_allocated(i) / 2**30, 2) for i in range(torch.cuda.device_count())],
                    code_sha={f: sha(os.path.join(os.path.dirname(__file__), f)) for f in ["common.py", "build_positions.py", "run_job.py"]})
        tmp = done + ".tmp"; json.dump(meta, open(tmp, "w"), indent=1); os.replace(tmp, done)
        print("DONE", json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
