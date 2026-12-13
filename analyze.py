import hashlib,json,math,random,sys
from pathlib import Path
folder=Path(sys.argv[1]);complete=json.loads((folder/'COMPLETE.json').read_text());journal=folder/'raw.jsonl';assert complete['responses']==144 and complete['journal_sha256']==hashlib.sha256(journal.read_bytes()).hexdigest()
cohort={c['id']:c for c in json.loads(Path('cohort.json').read_text())};records=[json.loads(s) for s in journal.read_text().splitlines()];responses=[r for r in records if r['status']=='response'];assert len(responses)==144
rows=[]
for r in responses:
 c=cohort[r['case_id']];raw=r['response'];obj=None;error=None
 try:
  obj=json.loads(raw['message']['content'])
  assert set(obj)=={'axis_start','first_value','second_value','reasoning_error','visualization_error','reason'}
  assert all(type(obj[k]) is bool for k in ['reasoning_error','visualization_error'])
  assert isinstance(obj['reason'],str)
  assert all(obj[k] is None or (type(obj[k]) in [int,float] and math.isfinite(obj[k])) for k in ['axis_start','first_value','second_value'])
  assert raw.get('done_reason')!='length'
 except (KeyError,TypeError,ValueError,AssertionError) as e:error=type(e).__name__
 valid=error is None
 exact=valid and all(obj[k]==c['truth'][k] for k in c['truth'])
 numeric=valid and all(obj[k] is not None and abs(obj[k]-c[k])<1e-6 for k in ['axis_start','first_value','second_value'])
 rows.append(dict(request_id=r['request_id'],case_id=c['id'],family=c['family'],arm=r['arm'],valid=valid,parse_error=error,parsed=obj,exact=bool(exact),numeric_exact=bool(numeric),done_reason=raw.get('done_reason'),prompt_tokens=raw.get('prompt_eval_count'),output_tokens=raw.get('eval_count'),wall_seconds=r['wall_seconds']))
rows.sort(key=lambda r:r['request_id']);arms={}
for arm in ['direct','evidence_first','explicit_rule']:
 selected=[r for r in rows if r['arm']==arm];arms[arm]={'n':48,'joint_exact':sum(r['exact'] for r in selected),'invalid':sum(not r['valid'] for r in selected),'truncated':sum(r['done_reason']=='length' for r in selected),'numeric_exact':sum(r['numeric_exact'] for r in selected),'clean_false_positives':sum(r['valid'] and (r['parsed']['reasoning_error'] or r['parsed']['visualization_error']) for r in selected if not any(cohort[r['case_id']]['truth'].values())),'clean_review_including_invalid':sum((not r['valid']) or r['parsed']['reasoning_error'] or r['parsed']['visualization_error'] for r in selected if not any(cohort[r['case_id']]['truth'].values())),'clean_denominator':12,'confusion':{}}
 for key in ['reasoning_error','visualization_error']:
  cm={'tp':0,'tn':0,'fp':0,'fn':0,'invalid':0}
  for r in selected:
   if not r['valid']:cm['invalid']+=1;continue
   y=cohort[r['case_id']]['truth'][key];pred=r['parsed'][key];cm['tp' if y and pred else 'fn' if y else 'fp' if pred else 'tn']+=1
  arms[arm]['confusion'][key]=cm
primary=[];vs_rule=[]
for family in sorted(set(c['family'] for c in cohort.values())):
 mean={a:sum(r['exact'] for r in rows if r['family']==family and r['arm']==a)/4 for a in arms}
 primary.append(mean['evidence_first']-mean['direct']);vs_rule.append(mean['evidence_first']-mean['explicit_rule'])
rng=random.Random(90998);boot=sorted(sum(rng.choice(primary) for _ in primary)/12 for _ in range(2000))
summary={'cases':48,'families':12,'responses':144,'arms':arms,'primary_joint_accuracy_difference':sum(primary)/12,'conditional_family_bootstrap95':[boot[49],boot[1949]],'evidence_minus_rule':sum(vs_rule)/12,'family_wins':sum(x>0 for x in primary),'family_losses':sum(x<0 for x in primary),'family_ties':sum(x==0 for x in primary),'transport_failures':sum(r['status']=='transport_error' for r in records)}
for name,value in [('evaluated.json',rows),('summary.json',summary)]: (folder/name).write_text(json.dumps(value,indent=2)+'\n')
print(json.dumps(summary,indent=2))
