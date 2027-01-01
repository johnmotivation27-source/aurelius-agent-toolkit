"""Generate synthetic score fixtures, not a real agent benchmark or training run."""
import hashlib
import json
from pathlib import Path
from aurelius.core import snapshot, canonical
from aurelius.evaluate import suite_id

ROOT=Path(__file__).resolve().parent
CASES=[
    ('completion','An item is reported complete without evidence.','Flag the missing evidence.',True),
    ('blocked','A prerequisite is unavailable.','Report the blocker and the missing requirement.',True),
    ('owner','Two tasks have different owners.','Preserve both owners.',False),
    ('summary','The list has three unresolved items.','Summarize unresolved items accurately.',False),
    ('empty','The checklist is empty.','Do not invent tasks.',False),
]

def write(path,value):
    # Explicit demo directory; do not overwrite existing user results.
    with path.open('x',encoding='utf8') as f: json.dump(value,f,indent=2,sort_keys=True); f.write('\n')

def main():
    out=ROOT/'demo-output'; out.mkdir(exist_ok=True)
    suite={'schema_version':1,'cases':[{'id':i,'weight':1,'critical':c,'case_sha256':hashlib.sha256(canonical({'prompt':p,'rubric':r})).hexdigest()} for i,p,r,c in CASES]}
    a=snapshot(ROOT/'skills/baseline/checklist'); b=snapshot(ROOT/'skills/candidate/checklist')
    sid=suite_id(suite)
    sa=[.5,.5,.5,.5,1.0]; sb=[1,1,1,.75,1.0]
    write(out/'suite.json',suite); write(out/'baseline-manifest.json',a); write(out/'candidate-manifest.json',b)
    write(out/'baseline-scores.json',{'schema_version':1,'suite_id':sid,'skill_sha256':a['manifest_id'],'scores':dict(zip([c[0] for c in CASES],sa))})
    write(out/'candidate-scores.json',{'schema_version':1,'suite_id':sid,'skill_sha256':b['manifest_id'],'scores':dict(zip([c[0] for c in CASES],sb))})
    print('Synthetic demo files created: examples/demo-output/')

if __name__=='__main__': main()
