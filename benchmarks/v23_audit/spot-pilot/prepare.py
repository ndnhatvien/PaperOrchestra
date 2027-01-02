from pathlib import Path
import base64,hashlib,json,random,shutil,re
from PIL import Image
import argparse
parser=argparse.ArgumentParser(description="Prepare deterministic blinded SPOT sample from adapter reviewer directory")
parser.add_argument('--reviewer-dir',type=Path,required=True)
parser.add_argument('--baseline-root',type=Path,required=True)
parser.add_argument('--candidate-root',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
dest=args.output.resolve()
dest.mkdir(exist_ok=False)
eligible=[]
allp=[]
for f in sorted(args.reviewer_dir.glob('*.json')):
    d=json.loads(f.read_text())
    chars=sum(len(b.get('text') or '') for b in d['content'] if b['type']=='text')
    meta={'source_id':f.stem,'text_chars':chars,'image_count':d['image_blocks']}
    allp.append(meta)
    if chars<=45000 and d['image_blocks']<=12: eligible.append(meta)
rng=random.Random(20270102)
chosen=rng.sample(eligible,8)
mapping={}
manifest=[]
for i,p in enumerate(chosen,1):
    case=f'C{i:02}'
    mapping[case]=p['source_id']
    paper=json.loads((args.reviewer_dir/f"{p['source_id']}.json").read_text())
    path=dest/'input'/case
    path.mkdir(parents=True)
    lines=[]
    images=[]
    for k,block in enumerate(paper['content'],1):
        if block['type']=='text':
            lines.append(f'[SPOT text block {k:03}]')
            lines.extend(block['text'].splitlines())
        else:
            m=re.fullmatch(r'data:image/(jpeg|png|webp);base64,(.+)',block['image_url']['url'],flags=re.S)
            if not m:
                raise ValueError('unsupported image format')
            ext={'jpeg':'jpg','png':'png','webp':'webp'}[m[1]]
            name=f'figure-{k:03}.{ext}'
            data=base64.b64decode(m[2],validate=True)
            (path/name).write_bytes(data)
            with Image.open(path/name) as im:
                wh=im.size;im.verify()
            lines.append(f'[SPOT image block {k:03}: {name}]')
            images.append({'file':name,'line':len(lines),'width':wh[0],'height':wh[1],'sha256':hashlib.sha256(data).hexdigest()})
    (path/'paper.txt').write_text('\n'.join(lines)+'\n')
    public={'case':case,'text_chars':p['text_chars'],'image_count':len(images),'images':images,'lines':len(lines),'paper_sha256':hashlib.sha256((path/'paper.txt').read_bytes()).hexdigest()}
    (path/'manifest.json').write_text(json.dumps(public,indent=2)+'\n')
    manifest.append(public)
# Assign method aliases by a second seeded permutation; file kept private.
aliases=['method-X','method-Y'];rng.shuffle(aliases)
assignment={aliases[0]:'V2.2',aliases[1]:'V2.3'}
for alias,version in assignment.items():
    src=args.baseline_root if version=='V2.2' else args.candidate_root
    method=dest/alias
    # Copy relevant, exact unchanged files and dependencies. Keep original path structure.
    for rel in ('skills/content-refinement-agent','skills/paper-orchestra/scripts','skills/shared','docs/v22-review.md','docs/v23-audit.md'):
        p=src/rel
        if not p.exists():continue
        q=method/rel
        q.parent.mkdir(parents=True,exist_ok=True)
        if p.is_dir():shutil.copytree(p,q,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        else:shutil.copy2(p,q)
    (dest/f'out-{alias}').mkdir()
(dest/'input'/'manifest.json').write_text(json.dumps({'sample_seed':20270102,'population':len(allp),'eligible':len(eligible),'thresholds':{'max_text_chars':45000,'max_images':12},'sample':manifest},indent=2)+'\n')
(dest/'private-mapping.json').write_text(json.dumps({'case_to_source':mapping,'method_to_version':assignment},indent=2)+'\n')
print('sample',[(r['case'],r['text_chars'],r['image_count']) for r in manifest])
print('method directories',aliases,'text chars',sum(m['text_chars'] for m in manifest),'images',sum(m['image_count'] for m in manifest))
