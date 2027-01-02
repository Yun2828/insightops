import argparse
from studio.runner import run_suite

p=argparse.ArgumentParser(description='Run local agent evaluations.')
p.add_argument('--mode',choices=['demo','claude'],default='demo')
p.add_argument('--split',choices=['development','held_out','all'],default='development')
p.add_argument('--version',choices=['A','B','both'],default='both')
p.add_argument('--trials',type=int,choices=[1,2,3],default=1)
p.add_argument('--model')
a=p.parse_args()
report=run_suite(a.split,('A','B') if a.version=='both' else (a.version,),a.mode,a.model,a.trials)
print('Mode:',report['mode'],'| Report ID:',report['id'])
for r in report['runs']:
    print(r['version'],r['case_id'],r['grade']['status'],r['status'],r['error'] or '')
print('Saved to runs/'+report['id']+'.json')
