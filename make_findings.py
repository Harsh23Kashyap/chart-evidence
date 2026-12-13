"""Write factual tables only after both amended collections are terminal and checked."""
import json
from pathlib import Path
A=Path('amended-instruct')
first=json.loads((A/'results/first/summary.json').read_text());fresh=json.loads((A/'results/fresh/summary.json').read_text());comparison=json.loads((A/'results/fresh-comparison.json').read_text())['summary']
def pct(x):return f'{100*x:.2f}%'
lines=['# Chart Evidence: findings and limits','',
'## Scope and the failed original attempt','',
'This is a balanced, deliberately authored48-pair chart/caption diagnostic, not a reproduction of MisVisBench or a general misinformation detector. Twelve value families cross two baselines with two caption forms. Images have explicit numerical labels. Ground truth follows the generator’s narrow conventions; nonzero axes are not universally misleading.','',
'The original qwen3-vl:2b attempt completed144requests but produced144empty/truncated final answers. It cannot support a prompt comparison. Its raw outputs and original35scientific seals remain unchanged. The planned original repeat was deferred explicitly. ORIGINAL_ATTEMPT.md documents this deviation.','',
'## Separate prospective runtime amendment','',
'Amendment ea0c263 was frozen before its first task request. It uses qwen3-vl:2b-instruct at a pinned digest and isolated Ollama0.40.22; the existing0.17.4 service was unchanged. Cases, images, schema, prompts, request order and384-token output budget remain unchanged. The amendment was designed after observing the original runtime failure, so it is a separate secondary experiment, not a replacement primary run. No task-output pilot, prompt tuning or classification retry.','',
'| Collection | Prompt | Joint correct /48 | Invalid | Truncated | Three numbers correct /48 | Clean false flags /12 | Clean review including invalid /12 |','|---|---|---:|---:|---:|---:|---:|---:|']
for run,s in [('First',first),('Fresh',fresh)]:
 for arm in ['direct','evidence_first','explicit_rule']:
  a=s['arms'][arm];lines.append(f"|{run}|{arm}|{a['joint_exact']}|{a['invalid']}|{a['truncated']}|{a['numeric_exact']}|{a['clean_false_positives']}|{a['clean_review_including_invalid']}|")
lines+=['',f"First amended evidence-first minus direct: {pct(first['primary_joint_accuracy_difference'])}. Conditional12-family bootstrap95% interval [{', '.join(map(pct,first['conditional_family_bootstrap95']))}]. Family wins/losses/ties: {first['family_wins']}/{first['family_losses']}/{first['family_ties']}. Evidence-first minus explicit-rule control: {pct(first['evidence_minus_rule'])}.",'',
'First amended truncated-axis detections (24 positive fixtures per arm; invalid outputs included): ' + ', '.join(k + ' ' + str(v['confusion']['visualization_error']['tp']) + '/24' for k,v in first['arms'].items()) + '. Numerical evidence accuracy and label accuracy must be read separately.','',
'The explicit-rule control deliberately supplies the authored criteria and is a strong instruction-aligned control. Any gain over direct alone does not establish novelty or advantage over clearer rules. The interval conditions on this small authored suite; it does not measure population uncertainty for social-media charts. If all outputs are invalid, the zero-valued comparison and interval are shared-failure artifacts and are unusable as equivalence evidence.','',
'## One unchanged fresh collection','',
f"Response text equal: {comparison['text_equal']}/144; same validity-and-label decisions: {comparison['decision_equal']}/144; same numerical outputs: {comparison['numeric_equal']}/144; both valid: {comparison['both_valid']}/144. Two invalid outputs count as matching failure states in decision agreement, not successful judgments. All mismatches remain in fresh-comparison.json. No rerun to force agreement.",'',
'## Application and evidence','',
'The review desk replays actual saved outputs beside the authored PNGs. Switch axis/caption, compare prompts, inspect exact known values, save a local review note and export a source-bound receipt. It does not call a live model or validate arbitrary uploaded charts. Review notes are personal judgments, not new experimental labels.','',
'Independent checkers reconstruct input labels, PNG geometry, every request and raw-response hash, JSON parsing, all outcomes/confusions, and family bootstrap without importing the collector/analyzer. verify_release.py additionally joins every runtime row and image to the saved science and checks fresh agreement. Hosting proof and native interaction QA are recorded separately; local checks alone do not establish deployment.','',
'## Reading and attribution','',
'Lalai, Shah, Pfister, Varma and Guo, [When Visuals Aren’t the Problem](https://arxiv.org/abs/2603.22368v2), all28physicalpages, references and appendices read. Their study has3015chart-caption pairs,14errorcategories and larger models. Caption reasoning and clean-chart over-flagging motivate this narrow diagnostic; evidence-first prompting is not claimed novel.','',
'Author code was selectively read privately at092b058a70e24d4c2137bf6e9f4003f97327cfff, not redistributed. No original social posts/images, benchmark predictions or paid/social APIs were used. All released chart PNGs and captions are newly authored. Model weights are separately licensed Apache2.0 and not bundled. No outreach sent.','']
Path('FINDINGS.md').write_text('\n'.join(lines))
