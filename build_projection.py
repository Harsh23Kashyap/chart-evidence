"""Build the review desk only from both complete, independently checked amended runs."""
import hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
AMENDED=ROOT/'amended-instruct'
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build():
 for folder in [ROOT,AMENDED]:
  for name,h in read(folder/'FREEZE.json').items():assert digest(folder/name)==h,name
 collections={}
 for run in ['first','fresh']:
  folder=AMENDED/'results'/run
  seal=read(folder/'COMPLETE.json');assert seal['responses']==144 and seal['journal_sha256']==digest(folder/'raw.jsonl')
  subprocess.run([str(ROOT/'.venv/bin/python'),'check.py',str(folder)],cwd=AMENDED,check=True)
  raw={r['request_id']:r for r in map(json.loads,(folder/'raw.jsonl').read_text().splitlines()) if r['status']=='response'}
  rows=read(folder/'evaluated.json')
  for row in rows:row['raw_text']=raw[row['request_id']]['response']['message']['content']
  collections[run]={'summary':read(folder/'summary.json'),'evaluated':rows,'journal_sha256':seal['journal_sha256']}
 comparison=read(AMENDED/'results/fresh-comparison.json')
 payload={'cases':read(AMENDED/'cohort.json'),'model':read(AMENDED/'MODEL.json'),'protocol_commit':'ea0c263','protocol_sha256':digest(AMENDED/'PROTOCOL.md'),'collections':collections,'reproduction':comparison['summary'],'original_attempt':{'protocol_commit':'6d3413e','preservation_commit':'dd1ae91','responses':144,'invalid':144,'truncated':144,'comparison_usable':False,'fresh_repeat_completed':False,'journal_sha256':digest(ROOT/'results/first/raw.jsonl')}}
 (ROOT/'website/data.json').write_text(json.dumps(payload,separators=(',',':'))+'\n')
 shutil.copytree(AMENDED/'images',ROOT/'website/images',dirs_exist_ok=True)
 print('Projected48cases,288amendedsavedresponses,24images; original failed attempt separate.')
if __name__=='__main__':build()
