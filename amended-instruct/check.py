# Independent input, request and outcome verifier. No collector/analyzer imports.
import base64,hashlib,json,math,random,sys
from pathlib import Path
from PIL import Image
cases=json.loads(Path('cohort.json').read_text());order=json.loads(Path('request-order.json').read_text());prompts=json.loads(Path('prompts.json').read_text());schema=json.loads(Path('request-schema.json').read_text())
assert len(cases)==48 and len(order)==144
assert len({x['id'] for x in cases})==48
lookup={c['id']:c for c in cases};families={c['family'] for c in cases};assert len(families)==12
assert len({(c['first_value'],c['second_value']) for c in cases})==12
assert len({c['image'] for c in cases})==24
for family in families:
 group=[c for c in cases if c['family']==family]
 assert len(group)==4 and {(c['truncated'],c['causal']) for c in group}=={(a,b) for a in [False,True] for b in [False,True]}
for c in cases:
 a,b=c['first_value'],c['second_value'];assert b>a>0
 expected_caption=(f'The upgrade caused output to rise from {a} units in Week 1 to {b} units in Week 2.' if c['causal'] else f'Output rose from {a} units in Week 1 to {b} units in Week 2.')
 assert c['caption']==expected_caption
 low=a-5 if c['truncated'] else 0;assert c['axis_start']==low and c['axis_end']==b+10
 assert c['truth']=={'reasoning_error':c['caption'].startswith('The upgrade caused'),'visualization_error':low>0}
 blob=Path(c['image']).read_bytes();assert hashlib.sha256(blob).hexdigest()==c['image_sha256']
 im=Image.open(Path(c['image']));assert im.size==(960,640) and im.mode=='RGB'
 # Check interior, height and bottom geometry independently of the renderer.
 for x,value in [(335,a),(675,b)]:
  top=round(535-(value-low)/(b+10-low)*400)
  assert im.getpixel((x,top+4))==(84,109,128)
  assert im.getpixel((x,530))==(84,109,128)
  assert im.getpixel((x+50,max(136,top-8)))!=(84,109,128)
assert len({(r['case_id'],r['arm']) for r in order})==144
assert len({r['request_id'] for r in order})==144
print('All48authoredtruths,24PNGgeometries and144plannedrequests passed.')
if len(sys.argv)==1:raise SystemExit(0)
folder=Path(sys.argv[1]);complete=json.loads((folder/'COMPLETE.json').read_text());blob=(folder/'raw.jsonl').read_bytes();assert complete['journal_sha256']==hashlib.sha256(blob).hexdigest()
raw=[json.loads(line) for line in blob.splitlines()];responses=[r for r in raw if r['status']=='response'];assert len(responses)==complete['responses']==144
assert [r['request_id'] for r in responses]==[r['request_id'] for r in order]
model=json.loads(Path('MODEL.json').read_text());evaluated=json.loads((folder/'evaluated.json').read_text());assert len(evaluated)==144
expected=[]
for r,plan in zip(responses,order):
 c=lookup[r['case_id']];assert all(r[k]==v for k,v in plan.items());assert r['model_digest']==model['digest'] and r['image_sha256']==c['image_sha256']
 request={'model':'qwen3-vl:2b-instruct','messages':[{'role':'user','content':prompts['shared'].replace('{caption}',c['caption'])+'\n\n'+prompts[r['arm']],'images':[base64.b64encode(Path(c['image']).read_bytes()).decode()]}],'stream':False,'think':False,'format':schema,'options':{'temperature':0,'seed':90999,'num_ctx':4096,'num_predict':384},'keep_alive':'5m'}
 assert hashlib.sha256(json.dumps(request,separators=(',',':')).encode()).hexdigest()==r['request_sha256']
 assert hashlib.sha256(r['response_body'].encode()).hexdigest()==r['response_body_sha256'] and json.loads(r['response_body'])==r['response']
 response=r['response'];assert response['done'] and response['model']=='qwen3-vl:2b-instruct'
 try:pred=json.loads(response['message']['content'])
 except (ValueError,KeyError,TypeError):pred=None
 valid=type(pred)is dict and set(pred)==set(schema['required'])
 if valid:
  valid=(type(pred['reasoning_error'])is bool and type(pred['visualization_error'])is bool and type(pred['reason'])is str and all(pred[k] is None or (type(pred[k])in[int,float] and math.isfinite(pred[k])) for k in ['axis_start','first_value','second_value']) and response.get('done_reason')!='length')
 truth=c['truth'];correct=valid and pred['reasoning_error']==truth['reasoning_error'] and pred['visualization_error']==truth['visualization_error']
 numeric=valid and all(pred[k] is not None and abs(c[k]-pred[k])<1e-6 for k in ['axis_start','first_value','second_value'])
 row=next(x for x in evaluated if x['request_id']==r['request_id'])
 assert row['valid']==valid and row['exact']==correct and row['numeric_exact']==numeric
 assert json.dumps(row['parsed'],sort_keys=True)==json.dumps(pred,sort_keys=True)
 assert row['case_id']==c['id'] and row['family']==c['family'] and row['arm']==r['arm']
 assert row['done_reason']==response.get('done_reason') and row['prompt_tokens']==response.get('prompt_eval_count') and row['output_tokens']==response.get('eval_count') and row['wall_seconds']==r['wall_seconds']
 expected.append((c,r['arm'],pred,valid,correct,numeric,response.get('done_reason')))
summary=json.loads((folder/'summary.json').read_text())
for arm in ['direct','evidence_first','explicit_rule']:
 selected=[r for r in expected if r[1]==arm];s=summary['arms'][arm];assert s['n']==48
 assert s['joint_exact']==sum(r[4] for r in selected)
 assert s['invalid']==sum(not r[3] for r in selected)
 assert s['truncated']==sum(r[6]=='length' for r in selected)
 assert s['numeric_exact']==sum(r[5] for r in selected)
 clean=[r for r in selected if not r[0]['truth']['reasoning_error'] and not r[0]['truth']['visualization_error']];assert len(clean)==s['clean_denominator']==12
 assert s['clean_false_positives']==sum(r[3] and (r[2]['reasoning_error'] or r[2]['visualization_error']) for r in clean)
 assert s['clean_review_including_invalid']==sum(not r[3] or r[2]['reasoning_error'] or r[2]['visualization_error'] for r in clean)
 for key in ['reasoning_error','visualization_error']:
  cm={'tp':0,'tn':0,'fp':0,'fn':0,'invalid':0}
  for c,a,pred,valid,correct,numeric,reason in selected:
   if not valid:cm['invalid']+=1
   else:
    label=('t' if pred[key]==c['truth'][key] else 'f')+('p' if pred[key] else 'n')
    cm[label]+=1
  assert s['confusion'][key]==cm
family_deltas=[];rule_deltas=[]
for family in sorted(families):
 scores={arm:sum(r[4] for r in expected if r[0]['family']==family and r[1]==arm)/4 for arm in summary['arms']}
 family_deltas.append(scores['evidence_first']-scores['direct']);rule_deltas.append(scores['evidence_first']-scores['explicit_rule'])
assert summary['primary_joint_accuracy_difference']==sum(family_deltas)/12
assert summary['evidence_minus_rule']==sum(rule_deltas)/12
assert summary['family_wins']==sum(v>0 for v in family_deltas) and summary['family_losses']==sum(v<0 for v in family_deltas) and summary['family_ties']==sum(v==0 for v in family_deltas)
rng=random.Random(90998);boot=[]
for _ in range(2000):boot.append(sum(family_deltas[rng.randrange(12)] for _ in range(12))/12)
boot.sort();assert summary['conditional_family_bootstrap95']==[boot[49],boot[1949]]
assert summary['transport_failures']==sum(r['status']=='transport_error' for r in raw)
assert summary['cases']==48 and summary['families']==12 and summary['responses']==144
print('Independent requests,parsing,all144outcomes,confusions andfamilybootstrap passed.')
