from pathlib import Path
import json,time,hashlib,zipfile,io,platform
import numpy as np
import torch,transformers
from .inference import load_model,Collector
from .analysis import analyze

def run(model_id,rows,run_id):
 start=time.time();torch.manual_seed(20260929);np.random.seed(20260929)
 torch.set_num_threads(4)
 outdir=Path('/results')/run_id/model_id.replace('/','--');outdir.mkdir(parents=True,exist_ok=True)
 (outdir/'input_rows.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
 model,tokenizer=load_model(model_id)
 lengths=[len(x) for x in tokenizer([r['text'] for r in rows],add_special_tokens=True).input_ids]
 excluded={r['item_id'] for r,n in zip(rows,lengths) if n>384}
 rows=[r for r,n in sorted(zip(rows,lengths),key=lambda z:(z[0]['group'],z[1])) if r['item_id'] not in excluded]
 (outdir/'exclusions.json').write_text(json.dumps({'max_tokens':384,'items':sorted(excluded)}))
 collector=Collector(model)
 arrays,meta=collector.run(tokenizer,rows,batch_size=8,max_tokens=384)
 collector.close()
 if not all(np.isfinite(arrays[k]).all() for k in ('mean','last','readout')):raise ValueError('Nonfinite representation')
 check=Collector(model);single,_=check.run(tokenizer,rows[:1],batch_size=1,max_tokens=384);check.close()
 a=arrays['last'][0].astype(float);b=single['last'][0].astype(float)
 padding_cosine=float(np.min((a*b).sum(-1)/(np.linalg.norm(a,axis=-1)*np.linalg.norm(b,axis=-1))))
 padding_rel=float(np.linalg.norm(a-b)/np.linalg.norm(a))
 if padding_cosine<.999 or padding_rel>.03:raise ValueError(f'Batch consistency failed {padding_cosine=} {padding_rel=}')
 # Retain activations on the private Modal volume for verification and SAE analysis.
 for name,array in arrays.items():np.save(outdir/f'{name}.npy',array)
 (outdir/'all_metadata.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in meta),encoding='utf-8')
 inference_end=time.time()
 result=analyze(arrays,meta,collector.counts,collector.tokens,outdir)
 result.update(model=model_id,run_id=run_id,seconds=time.time()-start,inference_seconds=inference_end-start,
   torch=torch.__version__,transformers=transformers.__version__,precision='bfloat16',
   gpu=torch.cuda.get_device_name(),excluded_items=len(excluded),seed=20260929,
   padding_min_layer_cosine=padding_cosine,padding_relative_l2=padding_rel,
   estimated_compute_usd=(time.time()-start)*(.001097+4*.0000131+64*.00000222))
 (outdir/'run_summary.json').write_text(json.dumps(result,indent=2))
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for p in outdir.iterdir():
   if p.suffix not in ('.npy',) and p.name!='input_rows.jsonl':z.write(p,p.name)
 return result,buf.getvalue()
