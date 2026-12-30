"""Offline audit for a saved GitHub result and its matching candidate artifact."""
import argparse
import math
import json
from pathlib import Path
import subprocess
import tempfile

import forge
import invent
import transfer
import adapt
from check_forge import verify


def audit(state,folder):
    entry = state['invent']['history'][-1]
    latest = state['transfer']['history'][-1]
    if entry['run'] != latest['run']:
        raise ValueError('run mismatch')
    expr = latest['expr']
    if not forge.valid(expr):
        raise ValueError('unknown rule')
    # Compare source as text. Never import or execute a downloaded artifact.
    with tempfile.TemporaryDirectory() as tmp:
        rebuilt = Path(tmp)/'rebuilt.py'
        forge.export(expr,rebuilt)
        assert rebuilt.read_text(encoding='utf8')==(folder/'rule.py').read_text(encoding='utf8')
    if latest['failure']:
        failed = json.loads((folder/'counterexample.json').read_text(encoding='utf8'))
        assert failed==latest['failure']
        assert verify(failed,expr)['saving']<0
    for j,d in enumerate(forge.DOMAINS):
        cases = transfer.cases(latest['task']['seed']+20+j,d,*latest['task']['env'])
        actual = [verify(case,expr)['saving'] for case in cases]
        assert actual==latest['tests'][d]['values']
    # Re-evaluate each generator contest from its original seed and inputs.
    assert entry['source']['expr']==expr
    if 'adapt' in state:
        item=state['adapt']['history'][-1]
        assert item['run']==entry['run']
        test=adapt.assess(expr,item['seed'],item['shift'],item['scan'])
        assert all(item[k]==v for k,v in test.items())
    if entry.get('metric_version',1)==1:
        # The original GitHub run used Python 3.12 compensated float summation.
        def legacy(stats):
            margins=[(v['wins']-v['losses'])/len(v['values']) for v in stats.values()]
            return [min(margins),math.fsum(margins)/len(margins),
                    -max(v['losses']/len(v['values']) for v in stats.values())]
        invent.criterion = legacy
    scores = invent.experiment(entry['recipes'],entry['source'],entry['seed'],entry['env'])
    assert scores==entry['rounds']
    for i,env in enumerate((entry['env'],entry['other']),1):
        check = invent.evaluate(entry['proposal'],entry['source'],entry['seed']+100*i,env)
        assert check==entry['checks'][i-1]
    print('MATCH',entry['run'],expr,'promotion',entry['promote'])


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('ref')
    cli.add_argument('folder',type=Path)
    args = cli.parse_args()
    raw = subprocess.check_output(['git','show',args.ref+':state.json'],cwd=Path(__file__).resolve().parent)
    audit(json.loads(raw),args.folder)
