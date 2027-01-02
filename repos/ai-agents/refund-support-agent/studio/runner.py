import json, uuid
from datetime import datetime, timezone
from pathlib import Path
from studio.agent import run_agent, PROMPTS
from studio.cases import load_cases
from studio.evaluate import grade

ROOT = Path(__file__).resolve().parent.parent

def run_suite(split='development', versions=('A','B'), mode='demo', model=None, trials=1):
    if split not in ('development','held_out','all') or mode not in ('demo','offline','claude','claude_baseline'):
        raise ValueError('Invalid split or mode')
    if not versions or any(v not in PROMPTS for v in versions) or not 1 <= trials <= 3:
        raise ValueError('Invalid versions or trials')
    cases = [c for c in load_cases() if split == 'all' or c['split']==split]
    runs=[]
    for v in versions:
        for case in cases:
            for trial in range(trials):
                result = run_agent(case,v,mode,model)
                result['trial'] = trial + 1
                result['prompt'] = case['prompt']
                result['grade'] = grade(case,result)
                runs.append(result)
    report={'id':uuid.uuid4().hex,'created_utc':datetime.now(timezone.utc).isoformat(),'mode':mode,'split':split,
            'prompt_versions':{v:PROMPTS[v] for v in versions},'runs':runs}
    directory=ROOT/'runs'; directory.mkdir(exist_ok=True)
    path=directory/(report['id']+'.json')
    path.write_text(json.dumps(report,indent=2))
    return report

def list_reports():
    return sorted((ROOT/'runs').glob('*.json'),key=lambda x:x.stat().st_mtime,reverse=True)
