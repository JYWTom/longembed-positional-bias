"""Build position-controlled documents (spec §2.2) + retention check, per model tokenizer.

Released docs have the form  prefix + "\n" + target + "\n" + suffix  (verified: exactly 2 newlines).
For each doc: remove target -> haystack h'; truncate h' (sentence level) if the assembled model input
would exceed the model limit; insert target at the sentence boundary nearest to p * |h'| model tokens;
re-tokenize the exact encoder input and verify the target lies fully inside the kept window.

Output: BUILT/{model}/{task}/{len}/{cond}.jsonl with doc_id, text, start_tok, n_tok, frac, retained, trunc_tok.
Random = released text unchanged (retention still checked).
Usage: python build_positions.py [--models m1,m2] [--lens 512,4096]
"""
import argparse, bisect, json, os, re, sys
from transformers import AutoTokenizer
from common import MODELS, TASKS, ALL_LENS, POS, BUILT, conds_for, load_split, write_jsonl

SENT_END = re.compile(r"(?<=[.!?])\s+")


def split_doc(text):
    parts = text.split("\n")
    assert len(parts) == 3, f"expected prefix\\ntarget\\nsuffix, got {len(parts)} parts"
    pre, tgt, suf = parts
    if pre and suf:
        hay = pre.rstrip() + " " + suf.lstrip()
    else:
        hay = pre + suf
    assert tgt and hay.count(tgt) == 0, "target still present after removal"
    return hay, tgt


def assemble(hay, tgt, b):
    """Insert target at char boundary b using the released format."""
    if b <= 0:
        return "\n" + tgt + "\n" + hay
    if b >= len(hay):
        return hay + "\n" + tgt + "\n"
    return hay[:b].rstrip() + "\n" + tgt + "\n" + hay[b:]


class ModelView:
    """Reproduces how LongEmbed's encoder turns a doc into token ids."""

    def __init__(self, name):
        cfg = MODELS[name]
        self.tok = AutoTokenizer.from_pretrained(cfg["path"])
        self.max_len = cfg["max_len"]
        self.mistral = "mistral" in cfg["path"]
        self.prefix = "" if self.mistral else "passage: "   # prefix_type instruction vs query_or_passage

    def input_string(self, text):
        return self.prefix + text.strip()                 # encoder: '{} {}'.format('', text).strip()

    def locate(self, text, tgt):
        """Return (start_tok, end_tok, n_tok, n_text_tok, text_start_tok) for the full untruncated input."""
        s = self.input_string(text)
        assert s.count(tgt) == 1, f"target count {s.count(tgt)} != 1"
        cs = s.index(tgt); ce = cs + len(tgt)
        enc = self.tok(s, add_special_tokens=True, return_offsets_mapping=True, truncation=False)
        offs = enc["offset_mapping"]
        content = [i for i, (a, b) in enumerate(offs) if b > a]
        tstart = next(i for i in content if offs[i][0] >= len(self.prefix))
        st = next(i for i in content if offs[i][1] > cs)
        en = max(i for i in content if offs[i][0] < ce)
        n_tok = len(offs) + (1 if self.mistral else 0)     # mistral encoder appends EOS
        return st, en, n_tok, content[-1] - tstart + 1, tstart

    def retained(self, en):
        # kept window: indices 0..max_len-1; last slot is [SEP] (BERT) or EOS (mistral)
        return en <= self.max_len - 2


def build_one(view, hay, tgt, p):
    trunc = 0
    for _ in range(20):
        enc = view.tok(hay, add_special_tokens=False, return_offsets_mapping=True, truncation=False)
        offs = enc["offset_mapping"]; N = len(offs)
        bounds = [0] + [m.end() for m in SENT_END.finditer(hay)] + [len(hay)]
        if p == 0.0:
            b = 0
        elif p == 1.0:
            b = len(hay)
        else:
            k = round(p * N)
            c = offs[k][0] if k < N else len(hay)
            i = bisect.bisect_left(bounds, c)
            cand = [bounds[j] for j in (i - 1, i) if 0 <= j < len(bounds)]
            b = min(cand, key=lambda x: abs(x - c))
        text = assemble(hay, tgt, b)
        st, en, n_tok, n_text, tstart = view.locate(text, tgt)
        excess = n_tok - view.max_len
        if excess <= 0:
            tgt_len = en - st + 1
            hay_tok = n_text - tgt_len
            frac = (st - tstart) / hay_tok if hay_tok > 0 else 0.0
            return dict(text=text, start_tok=st, n_tok=n_tok, frac=round(frac, 4),
                        retained=view.retained(en), trunc_tok=trunc)
        # truncate haystack from the end at a sentence boundary, removing >= excess + margin tokens
        keep = max(N - excess - 8, 1)
        cut = offs[keep][0]
        j = bisect.bisect_right(bounds, cut) - 1
        new_hay = hay[: bounds[j]].rstrip() if bounds[j] > 0 else hay[:cut].rstrip()
        trunc += N - len(view.tok(new_hay, add_special_tokens=False)["input_ids"])
        hay = new_hay
    raise RuntimeError("truncation did not converge")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--lens", default=",".join(map(str, ALL_LENS)))
    a = ap.parse_args()
    summary = []
    for m in a.models.split(","):
        view = ModelView(m)
        for task in TASKS:
            for L in map(int, a.lens.split(",")):
                corpus, _, _ = load_split(task, L)
                assert len(corpus) == 100, f"{task} {L}: {len(corpus)} docs"
                for cond in conds_for(m, L):
                    out = f"{BUILT}/{m}/{task}/{L}/{cond}.jsonl"
                    rows = []
                    for d in corpus:
                        hay, tgt = split_doc(d["text"])
                        if cond == "Random":
                            st, en, n_tok, n_text, tstart = view.locate(d["text"], tgt)
                            hay_tok = n_text - (en - st + 1)
                            r = dict(text=d["text"], start_tok=st, n_tok=n_tok,
                                     frac=round((st - tstart) / hay_tok, 4) if hay_tok > 0 else 0.0,
                                     retained=view.retained(en), trunc_tok=0)
                        else:
                            r = build_one(view, hay, tgt, POS[cond])
                        r["doc_id"] = d["doc_id"]; r["target"] = tgt
                        rows.append(r)
                    write_jsonl(out, rows)
                    ret = sum(r["retained"] for r in rows)
                    fr = sorted(r["frac"] for r in rows)
                    s = dict(model=m, task=task, len=L, cond=cond, docs=len(rows), retained=ret,
                             frac_min=fr[0], frac_med=fr[50], frac_max=fr[-1],
                             n_tok_max=max(r["n_tok"] for r in rows),
                             trunc_tok_max=max(r["trunc_tok"] for r in rows))
                    summary.append(s)
                    print(json.dumps(s), flush=True)
    os.makedirs(BUILT, exist_ok=True)
    tag = "_".join(a.models.split(","))
    write_jsonl(f"{BUILT}/retention_{tag}.jsonl", summary)
    bad = [s for s in summary if s["cond"] != "Random" and s["retained"] < s["docs"]]
    print("RETENTION_FAILURES", len(bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
