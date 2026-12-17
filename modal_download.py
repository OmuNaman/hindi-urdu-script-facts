"""CPU-only parallel model download; ephemeral HF secret, pinned revisions."""
import json,time
from pathlib import Path
import modal

app=modal.App('samewords-model-download')
volume=modal.Volume.from_name('samewords-research-models',create_if_missing=True)
image=modal.Image.debian_slim(python_version='3.11').pip_install('huggingface-hub==0.30.2','hf-xet==1.1.2')
if modal.is_local():
 from huggingface_hub import get_token
 hf_secret=modal.Secret.from_dict({'HF_TOKEN':get_token()})
else:hf_secret=modal.Secret.from_dict({})

@app.function(image=image,volumes={'/models':volume},secrets=[hf_secret],cpu=2,memory=4096,
              timeout=2400,retries=0,max_containers=5,scaledown_window=2)
def download(model_id,revision):
 from huggingface_hub import snapshot_download
 start=time.time()
 p=snapshot_download(model_id,revision=revision,local_dir='/models/'+model_id,
                     allow_patterns=['*.json','*.safetensors','*.model','tokenizer*','vocab*','merges*','*.bin','*.txt'],max_workers=8)
 volume.commit()
 return {'model':model_id,'revision':revision,'seconds':time.time()-start,
         'bytes':sum(x.stat().st_size for x in Path(p).rglob('*') if x.is_file())}

@app.local_entrypoint()
def main(config:str='configs/models.json', output:str='results/downloads.json'):
 specs=json.loads(Path(config).read_text())
 results=list(download.starmap([(s['id'],s['revision']) for s in specs if s['access']]))
 Path('results').mkdir(exist_ok=True)
 Path(output).write_text(json.dumps(results,indent=2))
 print(json.dumps(results,indent=2))

@app.function(image=image,volumes={'/models':volume},secrets=[hf_secret],cpu=2,memory=4096,
              timeout=1200,retries=0,max_containers=3,scaledown_window=2)
def download_sae(folder):
 from huggingface_hub import hf_hub_download
 base='/models/google/gemma-scope-9b-pt-res'
 for name in ('params.npz','hparams.json'):
  hf_hub_download('google/gemma-scope-9b-pt-res',folder+'/'+name,local_dir=base,
                  revision='f9b689815814972562d28082f9f7d65d7e01fdc8')
 volume.commit();return folder

@app.local_entrypoint()
def saes():
 paths=['layer_9/width_16k/average_l0_100','layer_20/width_16k/average_l0_68','layer_31/width_16k/average_l0_63']
 print(list(download_sae.map(paths)))
