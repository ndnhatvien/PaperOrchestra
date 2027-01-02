"""Freeze both reviewer arms, validate output and anchors, prepare blind evaluator input."""
from pathlib import Path
import hashlib,json,random,shutil
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--pilot',type=Path,required=True)
parser.add_argument('--gold',type=Path,required=True)
args=parser.parse_args()
root=args.pilot.resolve()
def load(path):
    def uniq(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError(f'duplicate key {k}')
            out[k]=v
        return out
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=uniq)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def norm(s):return ' '.join(s.split())
def anchor_valid(anchor,lines):
    if not isinstance(anchor,dict):return False
    lo,hi,excerpt=anchor.get('start'),anchor.get('end'),anchor.get('excerpt')
    return type(lo) is int and type(hi) is int and 1<=lo<=hi<=len(lines) and isinstance(excerpt,str) and len(norm(excerpt))>=8 and norm(excerpt) in norm('\n'.join(lines[lo-1:hi]))
manifest=load(root/'input/manifest.json')
mapping=load(root/'private-mapping.json')
source_gold=load(args.gold)
cases={p['case']:p for p in manifest['sample']}
if set(mapping['case_to_source'])!=set(cases):raise ValueError('manifest mismatch')
gold_by_case={c:[] for c in cases}
for c,p in mapping['case_to_source'].items():
    for g in source_gold:
        if g['paper_id']==p:
            gold_by_case[c].append({k:v for k,v in g.items() if k!='paper_id'})
    if not gold_by_case[c]:raise ValueError('unexpected no-gold paper')
method_map=mapping['method_to_version']
entries=[]
hashes={}
coverage={}
for arm in sorted(method_map):
    coverage[arm]={}
    for c,m in cases.items():
        f=root/f'out-{arm}'/f'{c}.json'
        hashes[f'{arm}/{c}']=sha(f)
        d=load(f)
        if d['case']!=c or not isinstance(d['findings'],list) or len(d['findings'])>5:
            raise ValueError(f'wrong case/count: {arm}/{c}')
        cov=d['coverage']
        want={r['file'] for r in m['images']}
        got=set(cov['images_inspected'])
        coverage[arm][c]={'text_reported_read':cov['text_read'] is True,'images_expected':len(want),
                          'images_reported_inspected':len(want&got),'missing_images':sorted(want-got),
                          'extra_images':sorted(got-want),'limitations':cov.get('limitations',[]),
                          'skill_tools':cov.get('skill_tools',[]),'method_files_read':cov.get('method_files_read',[])}
        paper_lines=(root/'input'/c/'paper.txt').read_text().splitlines()
        ids=set()
        for pred in d['findings']:
            if pred['id'] in ids or pred['priority'] not in ('P0','P1','P2','P3') or pred['verification'] not in ('confirmed','inconclusive'):
                raise ValueError(f'invalid finding {arm}/{c}: {pred}')
            ids.add(pred['id'])
            valid=anchor_valid(pred['anchor'],paper_lines)
            valid=valid and all(anchor_valid(a,paper_lines) for a in pred.get('other_anchors',[]))
            valid=valid and set(pred.get('images',[]))<=want
            entries.append({'arm':arm,'case':c,'original_id':pred['id'],'anchor_valid':valid,'prediction':pred})
# blind judge input omits original IDs, model-specific tool receipts/coverage and arm labels.
# Tool results remain frozen; tool names may reveal the version, so only rationale and precise claim are shown.
random.Random(817231).shuffle(entries)
blind_map={}
public_cases={c:{'case':c,'gold':gold_by_case[c],'predictions':[]} for c in cases}
for n,e in enumerate(entries,1):
    blind=f'Q{n:03}'
    blind_map[blind]={'arm':e['arm'],'case':e['case'],'original_id':e['original_id'],'anchor_valid':e['anchor_valid'],
                     'priority':e['prediction']['priority'],'verification':e['prediction']['verification'],
                     'tool_receipts_count':len(e['prediction'].get('tool_receipts',[]))}
    fields={k:e['prediction'][k] for k in ('category','anchor','issue','consequence','repair','verification','reason')}
    fields.update(other_anchors=e['prediction'].get('other_anchors',[]),images=e['prediction'].get('images',[]),
                  blind_id=blind,anchor_valid=e['anchor_valid'])
    public_cases[e['case']]['predictions'].append(fields)
judge=root/'judge-input'
judge.mkdir(exist_ok=False)
for c,d in public_cases.items():
    (judge/f'{c}.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
(root/'judge-output').mkdir(exist_ok=False)
(root/'frozen-manifest.json').write_text(json.dumps({'prediction_hashes':hashes,'blind_map':blind_map,'coverage':coverage,'gold_by_case':{c:[g['gold_id'] for g in gs] for c,gs in gold_by_case.items()}},indent=2)+'\n')
print('frozen predictions',len(entries),'gold',sum(map(len,gold_by_case.values())),'anchor validity',sum(e['anchor_valid'] for e in entries))
