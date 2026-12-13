"""Mechanical fresh-run comparison; added after collection start, before outcome inspection."""
import hashlib,json
from pathlib import Path
first=Path('results/first');fresh=Path('results/fresh')
def load(folder):
 seal=json.loads((folder/'COMPLETE.json').read_text());blob=(folder/'raw.jsonl').read_bytes();assert hashlib.sha256(blob).hexdigest()==seal['journal_sha256']
 responses={r['request_id']:r for r in map(json.loads,blob.splitlines()) if r['status']=='response'}
 evaluated={r['request_id']:r for r in json.loads((folder/'evaluated.json').read_text())};assert len(responses)==len(evaluated)==144
 return responses,evaluated
r1,e1=load(first);r2,e2=load(fresh);assert set(r1)==set(r2)==set(e1)==set(e2)
comparison=[]
for key in sorted(r1):
 a,b=r1[key],r2[key];x,y=e1[key],e2[key]
 assert a['request_sha256']==b['request_sha256'] and a['model_digest']==b['model_digest']
 validity=x['valid']==y['valid']
 labels=validity and ((not x['valid']) or all(x['parsed'][k]==y['parsed'][k] for k in ['reasoning_error','visualization_error']))
 numeric=x['valid'] and y['valid'] and all(x['parsed'][k]==y['parsed'][k] for k in ['axis_start','first_value','second_value'])
 comparison.append(dict(request_id=key,case_id=a['case_id'],arm=a['arm'],text_equal=a['response']['message']['content']==b['response']['message']['content'],validity_equal=validity,decision_equal=labels,numeric_equal=bool(numeric),both_valid=x['valid'] and y['valid'],first_exact=x['exact'],fresh_exact=y['exact']))
summary={name:sum(r[name] for r in comparison) for name in ['text_equal','validity_equal','decision_equal','numeric_equal','both_valid']}
summary.update(requests=144,decision_definition='Same validity; if valid, same two labels. Two invalid responses count as matching failure states, not successful judgments.',numeric_definition='Both responses valid and all three numerical fields equal, including null. Invalid pairs do not count.',implementation_timing='Auxiliary mechanical comparator added after first collection started, before outcomes were inspected; registered prompts, cases, primary metrics and frozen programs unchanged.')
Path('results/fresh-comparison.json').write_text(json.dumps({'summary':summary,'requests':comparison},indent=2)+'\n')
print(json.dumps(summary,indent=2))
