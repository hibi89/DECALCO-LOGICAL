"""Offline verification. Read an existing research-state snapshot from git."""
import copy
import json
import subprocess
import sys
import evolve
import run

ref = sys.argv[1] if len(sys.argv)>1 else 'origin/research-state'
state = json.loads(subprocess.check_output(['git','show',ref+':state.json']))
compare = run.plan.engine['compare']
p = evolve.bootstrap(state['q2'])
a = evolve.propose(p,1)
assert a == evolve.propose(p,1)
assert len(set(map(tuple,a['arms']['guided']+a['arms']['random'])))==24
p2 = copy.deepcopy(p)
p2['rows'][0]['scores']['uniform']['avg'] = -100
b = evolve.propose(p2,1)
assert b['target']=='uniform' and a['target']=='switch'
assert a['arms']['guided'] != b['arms']['guided']
print('feedback:',a['target'],b['target'],flush=True)
state.pop('evolution',None)
for seq in [1,2]:
    assert evolve.tick(state,run.series,compare,str(seq),seq,'offline')
    book = state['evolution']
    assert not evolve.tick(state,run.series,compare,str(seq),seq,'offline')
    assert book['total']==seq*evolve.GENERATIONS
    assert book['next']['number']==book['total']+1
    print(book['total'],book['wins'],book['next']['target'],flush=True)
    state = json.loads(json.dumps(state))
assert not evolve.tick(state,run.series,compare,'stale',1,'offline')
history = state['evolution']['history']
for prev,current in zip(history,history[1:]):
    assert current['task']==evolve.propose(prev['child'],prev['task']['number']+1)
    assert max(r['seed'] for r in prev['child']['rows'])+99 < current['task']['seed']
    assert current['task']['seed']+299 < min(r['seed'] for r in current['child']['rows'])
sample = history[0]
rerun = evolve.generation(sample['task'],run.series,compare)
assert all(sample[k]==v for k,v in rerun.items())
print('PASS: feedback, duplicate, restart, lineage, seeds, replay')
