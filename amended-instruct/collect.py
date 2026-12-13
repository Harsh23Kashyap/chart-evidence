import base64,hashlib,json,os,sys,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
BASE='http://127.0.0.1:11435'
def api(path):
 with urllib.request.urlopen(BASE+path,timeout=30) as r:return json.load(r)
def verify():
 for name,digest in json.loads(Path('FREEZE.json').read_text()).items():
  assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
 runtime=json.loads(Path('RUNTIME.json').read_text())
 assert hashlib.sha256(Path('../qa/isolated-ollama/ollama').read_bytes()).hexdigest()==runtime['binary_sha256'],'Runtime binary drift'
 provenance=json.loads(Path('MODEL.json').read_text())
 found=next(m for m in api('/api/tags')['models'] if m['name']=='qwen3-vl:2b-instruct')
 assert found['digest']==provenance['digest'],'Model digest drift'
 assert api('/api/version')['version']==provenance['server_version'],'Server version drift'
 return provenance
schema=json.loads(Path('request-schema.json').read_text())
def body(case,arm):
 prompts=json.loads(Path('prompts.json').read_text())
 text=prompts['shared'].replace('{caption}',case['caption'])+'\n\n'+prompts[arm]
 return {'model':'qwen3-vl:2b-instruct','messages':[{'role':'user','content':text,'images':[base64.b64encode(Path(case['image']).read_bytes()).decode()]}],'stream':False,'think':False,'format':schema,'options':{'temperature':0,'seed':90999,'num_ctx':4096,'num_predict':384},'keep_alive':'5m'}
def main():
 provenance=verify();out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
 journal=out/'raw.jsonl';cases={x['id']:x for x in json.loads(Path('cohort.json').read_text())};order=json.loads(Path('request-order.json').read_text());done={}
 if journal.exists():
  for line in journal.read_text().splitlines():
   r=json.loads(line)
   if r['status']=='response':
    assert r['request_id'] not in done;done[r['request_id']]=r
 def append(record):
  with journal.open('a') as f:f.write(json.dumps(record,separators=(',',':'))+'\n');f.flush();os.fsync(f.fileno())
 for planned in order:
  case=cases[planned['case_id']];payload=body(case,planned['arm']);encoded=json.dumps(payload,separators=(',',':')).encode();digest=hashlib.sha256(encoded).hexdigest()
  if planned['request_id'] in done:
   assert done[planned['request_id']]['request_sha256']==digest;continue
  for attempt in [1,2]:
   started=time.time();record=dict(**planned,attempt=attempt,request_sha256=digest,image_sha256=case['image_sha256'],model_digest=provenance['digest'],started_at=started)
   try:
    req=urllib.request.Request(BASE+'/api/chat',data=encoded,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=300) as response:
     raw=response.read();result=json.loads(raw)
    record.update(status='response',response=result,response_body=raw.decode(),response_body_sha256=hashlib.sha256(raw).hexdigest(),wall_seconds=time.time()-started)
    if result.get('error') or not result.get('done'):
     record['status']='service_incomplete';append(record);raise RuntimeError('Incomplete service response; collection stopped')
    append(record);done[planned['request_id']]=record;break
   except (urllib.error.URLError,TimeoutError,OSError) as error:
    status=getattr(error,'code',None);record.update(status='transport_error',http=status,error=str(error),wall_seconds=time.time()-started);append(record)
    if isinstance(error,urllib.error.HTTPError) and 400<=error.code<500:raise
    if attempt==2:raise
  print(f'Collected {len(done)}/{len(order)}',flush=True)
 assert len(done)==144
 (out/'COMPLETE.json').write_text(json.dumps({'responses':len(done),'model_digest':provenance['digest'],'journal_sha256':hashlib.sha256(journal.read_bytes()).hexdigest()},indent=2)+'\n')
if __name__=='__main__':main()
