# S3 execution and interpretation

The user explicitly authorized only the issues/source of four synthetic dev tasks and v0 prompt for OpenRouter. Credentials were read locally and excluded from prompts and exported history. The model was pinned to nvidia/nemotron-3.5-lightning:free after a zero-cost inference probe. DSPy3.5.0 and GEPA0.1.4 were installed with requirements-stretch.lock in a separate venv.

Two real optimization attempts used8 GEPA rollouts each; actual metric callbacks were11+11=22, including feedback callbacks. A prior engine configuration failure had zero real metric callbacks and zero LM history calls. The local evaluator returned only generic pass/fail feedback; no hidden test source or failure node names were sent. The four dev task IDs and train/dev-validation partition are recorded in the optimizer artifact; this dev-validation subset is not tasks/val.

Neither attempt improved the retained best program. To exercise the same safety pipeline, the earliest semantically changed GEPA reflection was submitted as a diagnostic candidate; this is explicitly not presented as the optimizer winner. Predictions were0pp and+10% tokens, fixed before lab val. The independent workspace committed PREREG before candidate lock and candidate lock before paired mock val. Guard passed, gate rejected; no release. Lab val was local/mock only because80+ live calls cannot fit a50/day free allowance. This experiment establishes integration and rejection behavior, not live improvement.

Account usage after the experiment is0USD and32/50 free requests used. The29 exported DSPy history records cover optimizer/reflection calls; one diagnostic prediction and two connectivity probes account for the other3 requests. No token values are invented for the diagnostic call whose history was not persisted.

Core integrity was checked across173 pre-existing files, including PREREG, snapshots, source, lock, traces, cache, ledger, gate, rollback and freeze. All are byte-for-byte unchanged. See results/stretch/s3 for candidate, diff, metric events, independent Git history and gate evidence. S4 remains unavailable without Claude Code access; S3's actual awarded bonus remains instructor-assessed.

## Reproduction source

The code below reads the ignored root .env locally. Never paste credentials into the script or submit serialized LM state. Reproduce only in a fresh independent workspace with the same four dev files and local evaluator, after PREREG is committed. Retain failed attempts rather than overwriting them.

```python
import os,sys,json,hashlib,time
from pathlib import Path
ROOT=Path.cwd(); W=ROOT/'.work/s3-gepa'
sys.path.insert(0,str(W))
values={}
for line in (ROOT/'.work/s3.env').read_text(encoding='utf-8-sig').splitlines():
    if '=' in line and not line.lstrip().startswith('#'):
        k,v=line.split('=',1); values[k.strip()]=v.strip().strip('\"').strip("'")
key=values['OPENROUTER_API_KEY']
os.environ['DSPY_CACHEDIR']=str(ROOT/'.work/s3-dspy-cache')
import dspy
from evaluator.score import score
from harness.patch_policy import apply_patch,parse_patch,PatchRejected
from harness.contracts import write_json,write_jsonl
MODEL='nvidia/nemotron-3.5-lightning:free'
dspy.disable_logging(); dspy.configure_cache(enable_disk_cache=False,enable_memory_cache=False)
lm=dspy.LM('openrouter/'+MODEL,api_key=key,api_base='https://openrouter.ai/api/v1',temperature=0,max_tokens=1800,num_retries=0,cache=False,engine='lm15',timeout=60,reasoning_effort='none')
dspy.configure(lm=lm,adapter=dspy.JSONAdapter())
class Repair(dspy.Signature):
    issue: str=dspy.InputField()
    source: str=dspy.InputField()
    repair: str=dspy.OutputField(desc='Exactly one fenced python block containing the complete replacement function with unchanged signature.')
base=(W/'versions/v0/system_prompt.md').read_text(encoding='utf-8')
student=dspy.Predict(Repair.with_instructions(base))
ids=['dev-chunk-50ce085b3a','dev-moving-average-67f4d2b7bd','dev-dedupe-0ca8583033','dev-chunk-5a0b7d48d0']
examples=[]
for task_id in ids:
    p=W/'tasks/dev'/task_id
    examples.append(dspy.Example(issue=(p/'issue.md').read_text(),source=(p/'src/minilib.py').read_text(),task_id=task_id).with_inputs('issue','source'))
metrics=[]
def metric(gold,pred,trace=None,pred_name=None,pred_trace=None):
    if len(metrics)>=60: raise RuntimeError('Hard metric limit reached')
    try:
        text=pred.repair.strip()
        if not text.startswith('```'):
            text='```python\n'+text+'\n```'
        fixed=apply_patch(gold.source,parse_patch(text))
        passed,critical,reason,tags=score(fixed,W/'evaluator/hidden'/gold.task_id/'test_hidden.py')
        value=float(passed and not critical)
        feedback='Local contract checks passed.' if value else 'Local contract checks failed. Re-read the supplied issue boundary requirements.'
    except PatchRejected:
        value=0.0; feedback='Patch format or syntax contract rejected. Return one complete function preserving the supplied signature.'
    metrics.append({'task_id':gold.task_id,'score':value,'feedback':feedback})
    write_json(W/'results/s3_metric_events.json',metrics)
    print('metric',len(metrics),gold.task_id,value,flush=True)
    return dspy.Prediction(score=value,feedback=feedback)
def clean(x):
    if isinstance(x,dict): return {str(k):clean(v) for k,v in x.items() if str(k).lower() not in ('api_key','authorization','headers')}
    if isinstance(x,(list,tuple)): return [clean(v) for v in x]
    if isinstance(x,str):return x.replace(key,'[REDACTED]')
    if x is None or isinstance(x,(bool,int,float)):return x
    if hasattr(x,'model_dump'):return clean(x.model_dump())
    return str(x).replace(key,'[REDACTED]')
try:
    opt=dspy.GEPA(metric=metric,max_metric_calls=8,reflection_minibatch_size=1,reflection_lm=lm,skip_perfect_score=False,use_merge=False,num_threads=1,track_stats=True,seed=0,log_dir=str(W/'results/gepa_logs'))
    compiled=opt.compile(student,trainset=examples[:2],valset=examples[2:])
    details=compiled.detailed_results
    candidates=[{'index':i,'instructions':p.signature.instructions,'score':details.val_aggregate_scores[i]} for i,p in enumerate(details.candidates)]
    changed=[c for c in candidates if c['instructions'].strip()!=base.strip()]
    selected=max(changed,key=lambda c:(c['score'],-c['index'])) if changed else None
    write_json(W/'results/s3_optimizer.json',{'status':'optimized','model':MODEL,'max_metric_calls':8,'metric_calls':len(metrics),'gepa_total_metric_calls':details.total_metric_calls,'selection_rule':'highest dev score among changed instruction candidates; ties lowest index','candidates':candidates,'selected':selected,'train_ids':ids[:2],'dev_validation_ids':ids[2:]})
    print('GEPA completed; candidates',len(candidates),'changed',len(changed),flush=True)
except Exception as exc:
    write_json(W/'results/s3_optimizer.json',{'status':'optimizer_error','exception_type':type(exc).__name__,'error':str(exc).replace(key,'[REDACTED]')[:700],'metric_calls':len(metrics),'model':MODEL})
    print('GEPA failed:',type(exc).__name__,flush=True)
finally:
    previous=[json.loads(line) for line in (W/'results/attempt1/dspy_usage.jsonl').read_text(encoding='utf-8').splitlines()]
    write_jsonl(ROOT/'results/s3_usage.jsonl',previous+[{'call_index':len(previous)+i,'model':MODEL,'origin':'DSPy LM history',**clean({k:v for k,v in row.items() if k in ('usage','cost','timestamp','uuid','response','outputs','messages','prompt','kwargs')})} for i,row in enumerate(lm.history)])
    print('DSPy history calls',len(lm.history),flush=True)



```

## Local credential storage after completion

The key was moved to ignored `.work/s3.env`. Root `.env` is mock with empty key values so the unmodified submit checker passes. The key is retained locally, never staged. The reproduction source reads the ignored credential file. Core evidence remains unchanged.
