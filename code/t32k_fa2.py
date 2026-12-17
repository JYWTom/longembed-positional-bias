import time, torch
from transformers import AutoModel, AutoConfig
p="intfloat/e5-mistral-7b-instruct"
c=AutoConfig.from_pretrained(p); c._attn_implementation="flash_attention_2"; c.use_cache=False; c.sliding_window=None; c.rope_theta=100000
m=AutoModel.from_pretrained(p,config=c,torch_dtype=torch.float16,device_map="auto",max_memory={i:"10GiB" for i in range(torch.cuda.device_count())}).eval()
for L in [32768]:
    ids=torch.randint(1000,30000,(1,L),device="cuda:0")
    for k in range(3):
        torch.cuda.synchronize(); t=time.time()
        with torch.no_grad(), torch.cuda.amp.autocast(): m(input_ids=ids,attention_mask=torch.ones_like(ids))
        torch.cuda.synchronize(); print(L, round(time.time()-t,2),"s", [round(torch.cuda.max_memory_allocated(i)/2**30,2) for i in range(torch.cuda.device_count())], flush=True)
