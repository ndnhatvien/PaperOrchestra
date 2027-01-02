"""Score blind scientific adjudication using one-to-one SPOT matching per arm."""
from pathlib import Path
from functools import lru_cache
import json,random,hashlib,statistics
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--pilot',type=Path,required=True)
args=parser.parse_args()
root=args.pilot.resolve()
def load(path):
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError(f"duplicate JSON key {k}")
            out[k]=v
        return out
    return json.loads(path.read_text(),object_pairs_hook=unique)
frozen=load(root/'frozen-manifest.json')
mapping=load(root/'private-mapping.json')['method_to_version']
by_case=frozen['gold_by_case']
# verify predictions unchanged after adjudication
for key,value in frozen['prediction_hashes'].items():
    arm,c=key.split('/')
    p=root/f'out-{arm}'/f'{c}.json'
    if hashlib.sha256(p.read_bytes()).hexdigest()!=value:raise ValueError('prediction changed')
resolved={}
for c, gold in by_case.items():
    p=root/'judge-output'/f'{c}.json'
    d=load(p)
    if d['case']!=c:raise ValueError('adjudication wrong case')
    for row in d['judgments']:
        q=row['blind_id']
        if q in resolved or q not in frozen['blind_map'] or frozen['blind_map'][q]['case']!=c:raise ValueError('duplicate/unknown judgement')
        if row['validity'] not in ('supported','unsupported','inconclusive') or not row['reason'].strip():raise ValueError('bad judgement')
        if not isinstance(row['gold_matches'],list) or len(row['gold_matches'])!=len(set(row['gold_matches'])) or not set(row['gold_matches'])<=set(gold):raise ValueError('invalid match')
        # exact strict gold match requires supported finding and valid anchor
        if row['gold_matches'] and row['validity']!='supported':raise ValueError('match needs supported')
        resolved[q]=row
if set(resolved)!=set(frozen['blind_map']):raise ValueError('missing judgments')
# use maximum-cardinality bipartite match, ensuring each prediction and annotation used once
def maxmatch(preds,gold):
    ordered=sorted(preds); gold=sorted(gold); edges={q:sorted(set(resolved[q]['gold_matches'])&set(gold)) if frozen['blind_map'][q]['anchor_valid'] else [] for q in ordered}
    partner={}
    def augment(q,seen):
        for g in edges[q]:
            if g in seen:continue
            seen.add(g)
            if g not in partner or augment(partner[g],seen):
                partner[g]=q;return True
        return False
    for q in ordered:augment(q,set())
    return partner
def rate(n,d):return n/d if d else None
def metric(n,g,p):return {'matches':n,'gold':g,'predictions':p,'precision':rate(n,p),'recall':rate(n,g),'f1':rate(2*n,g+p)}
all_results={}
case_stats={}
for arm,version in mapping.items():
    case_stats[version]={}
    for c,gold in by_case.items():
        preds=[q for q,e in frozen['blind_map'].items() if e['arm']==arm and e['case']==c]
        matched=maxmatch(preds,gold)
        counts={k:0 for k in ('supported','unsupported','inconclusive','invalid_anchor','unsupported_P0_P1','tool_receipts')}
        for q in preds:
            e=frozen['blind_map'][q]
            if not e['anchor_valid']:counts['invalid_anchor']+=1
            else:counts[resolved[q]['validity']]+=1
            if (not e['anchor_valid'] or resolved[q]['validity']=='unsupported') and e['priority'] in ('P0','P1'):counts['unsupported_P0_P1']+=1
            counts['tool_receipts']+=e['tool_receipts_count']
        case_stats[version][c]={**metric(len(matched),len(gold),len(preds)),**counts,'gold_hit_ids':sorted(matched)}
    rows=list(case_stats[version].values())
    totals={k:sum(r[k] for r in rows) for k in ('matches','gold','predictions','supported','unsupported','inconclusive','invalid_anchor','unsupported_P0_P1','tool_receipts')}
    all_results[version]={**totals,**metric(totals['matches'],totals['gold'],totals['predictions']),'judge_supported_fraction':rate(totals['supported'],totals['predictions'])}
    cov=frozen['coverage'][arm]
    all_results[version]['coverage']={'papers_reported_read':sum(x['text_reported_read'] for x in cov.values()),
                                      'images_expected':sum(x['images_expected'] for x in cov.values()),
                                      'images_reported_inspected':sum(x['images_reported_inspected'] for x in cov.values())}
# paired case-level bootstrap intervals are descriptive due selected small, nonrepresentative sample
rng=random.Random(20270102); cases=sorted(by_case)
differences={k:[] for k in ('precision','recall','f1')}
for _ in range(10000):
    sample=rng.choices(cases,k=len(cases)); vals={}
    for v,rows in case_stats.items():
        vals[v]=metric(*(sum(rows[c][k] for c in sample) for k in ('matches','gold','predictions')))
    for k in differences:
        if vals['V2.3'][k] is not None and vals['V2.2'][k] is not None:differences[k].append(vals['V2.3'][k]-vals['V2.2'][k])
ci={}
for k,x in differences.items():
    x.sort()
    ci[k]={'delta':all_results['V2.3'][k]-all_results['V2.2'][k] if all_results['V2.3'][k] is not None and all_results['V2.2'][k] is not None else None,
           'percentile_95':[x[int(.025*(len(x)-1))],x[int(.975*(len(x)-1))]] if x else None}
out={'results':all_results,'case_stats':case_stats,'paired_case_bootstrap':ci,'scope':'One reviewer model per arm, checkpointed initial and resumed contexts; two blind judge contexts on disjoint cases, one judgment per prediction; selected sample only. Gold nonmatches not automatically false positives. No true negative papers. No measured billed tokens.'}
(root/'results-private.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'results':all_results,'paired_case_bootstrap':ci},indent=2))
