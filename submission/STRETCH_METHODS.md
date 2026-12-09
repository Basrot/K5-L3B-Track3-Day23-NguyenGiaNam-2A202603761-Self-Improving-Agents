# Reproducible S1, S2 and S6 experiments

Run this script on Linux from a copy of this repository. It uses /tmp/lab23-stretch and refuses to overwrite an existing experiment. Exported evidence is kept separate from the core ledger.

`python
"""Run S1/S2/S6 in isolated Linux workspaces; never write to core ledger."""
import json, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, '/lab')
from harness.contracts import write_json, write_jsonl, read_json, file_hash
from harness.llm import LabLLM
from harness.agent import run_task
from tools.drift_series import alerts, reliability
from tools.winners_curse import simulate
from starter.guard import check_candidate
CORE=Path('/lab')
OUT=CORE/'results/stretch'
OUT.mkdir(parents=True,exist_ok=True)
ROOT=Path('/tmp/lab23-stretch')
ROOT.mkdir(exist_ok=True)
def workspace(name):
    root=ROOT/name
    if root.exists():
        raise RuntimeError('Refusing to overwrite experiment '+name)
    root.mkdir()
    for folder in ['tasks','evaluator','versions']:
        shutil.copytree(CORE/folder,root/folder,ignore=shutil.ignore_patterns('__pycache__'))
    for name in ['budget.json','.env.example','MUTABLE.json']:
        shutil.copyfile(CORE/name,root/name)
    return root

def candidate(root,name,lesson,memory=None):
    path=root/'candidates'/name
    shutil.copytree(root/'versions/v0',path)
    if lesson:
        p=path/'system_prompt.md'
        p.write_text(p.read_text()+'\n'+lesson+'\n',encoding='utf-8')
    if memory is not None:
        write_jsonl(path/'memory.jsonl',memory)
    return path

def measure(root,config,split,label):
    llm=LabLLM(root)
    rows=[run_task(task,config,config.name,llm,label) for task in sorted((root/'tasks'/split).iterdir()) if task.is_dir()]
    dest=OUT/root.name/(label+'.jsonl')
    write_jsonl(dest,rows)
    return rows

def score(rows):
    return {'passed':sum(r['passed'] for r in rows),'total':len(rows),'rate':sum(r['passed'] for r in rows)/len(rows)}
def archive(root):
    dest=OUT/root.name
    if (root/'.cache/llm').is_dir():
        shutil.copytree(root/'.cache/llm',dest/'llm_cache',dirs_exist_ok=True)
    for folder in ['results','candidates']:
        if (root/folder).exists():
            shutil.copytree(root/folder,dest/folder,dirs_exist_ok=True)

# S1: family retrieval and explicit TTL on a fixed clock; evaluate actual drift tasks.
r=workspace('s1')
old={'family':'chunk','created_at':'2026-11-01T00:00:00Z','ttl':7*86400,'lesson':'For empty input, return an empty list rather than raising an exception.'}
from datetime import datetime,timezone
created=datetime.fromisoformat(old['created_at'].replace('Z','+00:00'))
clocks=['2026-11-02T00:00:00Z','2026-12-09T00:00:00Z']
conditions=[]
all_rows=[]
for index,clock in enumerate(clocks):
    now=datetime.fromisoformat(clock.replace('Z','+00:00'))
    selected=[old] if (now-created).total_seconds()<old['ttl'] else []
    rows=[]
    for task in sorted((r/'tasks/drift').iterdir()):
        if not task.is_dir(): continue
        family=read_json(task/'meta.json')['family']
        retrieved=[m for m in selected if m['family']==family]
        cfg=candidate(r,f'ttl{index}_{task.name}','For batching, reject empty input and nonpositive sizes, and retain the final partial batch.',retrieved)
        rows.append(run_task(task,cfg,cfg.name,LabLLM(r),'s1-'+str(index)))
    write_jsonl(OUT/'s1'/f'drift-{index}.jsonl',rows)
    all_rows.append(rows)
    conditions.append({'clock':clock,'memory_selected_before_family_filter':selected,'score':score(rows)})
a={x['task_id']:x for x in all_rows[0]}
flips=[{'task_id':x['task_id'],'before':a[x['task_id']]['passed'],'after':x['passed']} for x in all_rows[1] if a[x['task_id']]['passed']!=x['passed']]
write_json(CORE/'results/s1_memory.json',{'mode':'mock','memory':old,'retrieval':'family equality AND elapsed seconds < ttl','conditions':conditions,'flips':flips,'limitation':'Stale memory is an intentionally wrong counterexample; no observed flip means this mock measurement does not demonstrate a TTL benefit.' if not flips else 'Synthetic mock counterexample, not a real-model efficacy claim.'})
archive(r)
print('S1 complete',flush=True)

# S2: five candidates defined before any val measurement, all from dev contracts.
r=workspace('s2')
lessons=[
'For batching, reject empty input and nonpositive sizes and retain the final partial batch.',
'For rolling means, reject nonpositive windows and windows longer than input, including empty input.',
'For deduplication, keep first occurrences in encounter order, accept list items, reverse the output when requested and drop the configured sentinel.',
'For batching, reject empty input and nonpositive sizes and retain the final partial batch. For rolling means, reject nonpositive windows and windows longer than input, including empty input.',
read_json(CORE/'submission/idea.json')['lesson']]
write_json(OUT/'s2/design.json',{'lessons':lessons,'selection':'maximum val passed; ties lowest candidate index','source':'dev chunk, moving_average, dedupe issue contracts; no val-driven rewriting'})
results=[]
for i,lesson in enumerate(lessons):
    cfg=candidate(r,'search'+str(i+1),lesson)
    guard=check_candidate(r/'versions/v0',cfg,read_json(r/'MUTABLE.json'),{'tasks':[t for t in read_json(r/'tasks/index.json')['tasks'] if t['split']=='val']})
    assert guard.ok,guard
    rows=measure(r,cfg,'val','candidate'+str(i+1))
    results.append({'candidate':cfg.name,'score':score(rows),'guard':guard.ok})
    print('S2',i+1,score(rows),flush=True)
winner=max(range(5),key=lambda i:results[i]['score']['passed'])
held=measure(r,r/'candidates'/results[winner]['candidate'],'val_b','selected-val-b')
write_json(CORE/'results/s2_search.json',{'mode':'mock','candidates':results,'selection_rule':'maximum val passed; ties lowest candidate index','selected':results[winner]['candidate'],'val_b':score(held),'simulation':simulate(),'independence':'val_b measured only after choosing winner; core untouched'})
archive(r)
print('S2 complete',flush=True)

# S6: three independent workspaces, same locked core v1, no shared cache.
mat={}
conditions=[]
for i in range(3):
    r=workspace('s6-run'+str(i+1))
    cfg=r/'candidates/v1'
    shutil.copytree(CORE/'candidates/v1',cfg)
    rows=measure(r,cfg,'val','reliability'+str(i+1))
    for row in rows: mat.setdefault(row['task_id'],[]).append(row['passed'])
    conditions.append({'run':i+1,'mode':'mock','seed':rows[0]['seed'],'model':rows[0]['model'],'config_hash':rows[0]['config_hash'],'cache':'fresh workspace','score':score(rows)})
    archive(r)
    print('S6',i+1,flush=True)
write_json(CORE/'results/s6_reliability.json',{'conditions':conditions,**reliability([mat[k] for k in sorted(mat)]),'task_results':mat,'weekly_alerts':alerts(),'alert_weeks':[r['week'] for r in alerts() if r['alert']],'limitation':'mock is deterministic so pass@3 equals pass^3; no empirical live variability measured'})
print('S6 complete',flush=True)

`

## Additional family-transfer TTL experiment

`python
# Extend S1 with three family-specific old lessons, reporting every condition.
exec(open('/lab/.work/run_stretch.py',encoding='utf-8-sig').read().split('# S1:')[0])
r=workspace('s1-transfer')
memories=[{'family':family,'created_at':'2026-11-01T00:00:00Z','ttl':604800,'lesson':lesson} for family,lesson in [('chunk','For batching, reject empty input and nonpositive sizes.'),('moving_average','For rolling means, reject empty input and windows longer than the input.'),('dedupe','For deduplication, retain the first occurrence of each item in encounter order and reverse output only when requested.')]]
conditions=[]; measurements=[]
for expired in [False,True]:
    rows=[]
    for task in sorted((r/'tasks/drift').iterdir()):
        if not task.is_dir(): continue
        family=read_json(task/'meta.json')['family']
        selected=[] if expired else [m for m in memories if m['family']==family]
        cfg=candidate(r,('expired_' if expired else 'active_')+task.name,'',selected)
        rows.append(run_task(task,cfg,cfg.name,LabLLM(r),'s1-transfer-'+str(expired)))
    write_jsonl(OUT/'s1-transfer'/('expired.jsonl' if expired else 'active.jsonl'),rows)
    conditions.append({'clock':'2026-12-09T00:00:00Z' if expired else '2026-11-02T00:00:00Z','score':score(rows),'expired':expired})
    measurements.append(rows)
before={x['task_id']:x for x in measurements[0]}
flips=[{'task_id':x['task_id'],'family':x['family'],'before':before[x['task_id']]['passed'],'after':x['passed']} for x in measurements[1] if before[x['task_id']]['passed']!=x['passed']]
p=CORE/'results/s1_memory.json'; data=read_json(p)
data['additional_transfer_experiment']={'memories':memories,'conditions':conditions,'flips':flips,'design':'Old lessons derived from dev contracts, transferred by exact family match to drift. Both active and expired conditions measured; no candidate rewritten after results.'}
write_json(p,data); archive(r)
print('S1 transfer',conditions,flips,flush=True)

`
