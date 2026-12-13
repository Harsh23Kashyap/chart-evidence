"""Verify sealed evidence, independent scoring and every runtime projection."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
A=ROOT/'amended-instruct'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for folder in [ROOT,A]:
 for name,h in read(folder/'FREEZE.json').items():assert sha(folder/name)==h,name
subprocess.run([sys.executable,'check.py','results/first'],cwd=ROOT,check=True)
web=read(ROOT/'website/data.json');assert web['cases']==read(A/'cohort.json') and web['model']==read(A/'MODEL.json') and web['protocol_commit']=='ea0c263' and web['protocol_sha256']==sha(A/'PROTOCOL.md')
assert web['original_attempt']=={'protocol_commit':'6d3413e','preservation_commit':'dd1ae91','responses':144,'invalid':144,'truncated':144,'comparison_usable':False,'fresh_repeat_completed':False,'journal_sha256':sha(ROOT/'results/first/raw.jsonl')}
by_run={}
for run in ['first','fresh']:
 folder=A/'results'/run
 subprocess.run([sys.executable,'check.py','results/'+run],cwd=A,check=True)
 raw={r['request_id']:r for r in map(json.loads,(folder/'raw.jsonl').read_text().splitlines()) if r['status']=='response'}
 rows=read(folder/'evaluated.json');expected=[]
 for r in rows:expected.append(dict(r,raw_text=raw[r['request_id']]['response']['message']['content']))
 assert web['collections'][run]=={'summary':read(folder/'summary.json'),'evaluated':expected,'journal_sha256':sha(folder/'raw.jsonl')}
 by_run[run]={r['request_id']:r for r in expected}
comparison=read(A/'results/fresh-comparison.json');assert web['reproduction']==comparison['summary']
assert {r['request_id'] for r in comparison['requests']}==set(by_run['first'])==set(by_run['fresh'])
counts={k:0 for k in ['text_equal','validity_equal','decision_equal','numeric_equal','both_valid']}
for item in comparison['requests']:
 x,y=[by_run[r][item['request_id']] for r in ['first','fresh']]
 assert x['case_id']==y['case_id']==item['case_id'] and x['arm']==y['arm']==item['arm']
 valid=x['valid']==y['valid'];labels=valid and (not x['valid'] or all(x['parsed'][k]==y['parsed'][k] for k in ['reasoning_error','visualization_error']))
 expected={'text_equal':x['raw_text']==y['raw_text'],'validity_equal':valid,'decision_equal':labels,'numeric_equal':bool(x['valid'] and y['valid'] and all(x['parsed'][k]==y['parsed'][k] for k in ['axis_start','first_value','second_value'])),'both_valid':x['valid'] and y['valid']}
 for k,v in expected.items():assert item[k]==v;counts[k]+=v
 assert item['first_exact']==x['exact'] and item['fresh_exact']==y['exact']
for k,v in counts.items():assert comparison['summary'][k]==v
assert len(comparison['requests'])==comparison['summary']['requests']==144
for c in web['cases']:assert sha(ROOT/'website'/c['image'])==c['image_sha256']
for name,h in read(ROOT/'publication-manifest.json')['files'].items():assert sha(ROOT/'website'/name)==h,name
assert set(read(ROOT/'publication-manifest.json')['files'])=={str(p.relative_to(ROOT/'website')) for p in (ROOT/'website').rglob('*') if p.is_file()}
subprocess.run(['node','--check','website/app.mjs'],cwd=ROOT,check=True)
print('Original failed attempt, amended seals,288scored projections,24images,fresh agreement andruntimehashes passed.')
