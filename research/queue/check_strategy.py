"""Budget, replay, residual and standalone decoder regression tests."""
import json
import random
from pathlib import Path
import subprocess
import sys
import tempfile
import league
import sequence
import strategy
from check_sequence import independent


def check(policy):
    assert strategy.valid(policy)
    rng=random.Random(74)
    for n in (64,255,2048):
        for x in ([0]*n,[i%9 for i in range(n)],[rng.randint(-4096,4096) for _ in range(n)]):
            for method in ['fixed','q7','random',policy]:
                c=strategy.Column(x)
                result=c.search(method)
                assert len(c.sizes)==len(result['tried'])==len(set(result['tried']))==12
                assert result['size']==min(result['sizes'])<=c.base
                assert independent(c.blob(result['winner']))==x
                assert strategy.Column(x).search(method)==result
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        tool=root/'standalone.py'
        strategy.export(policy,tool)
        (root/'data.json').write_text(json.dumps(x),encoding='utf8')
        for args in [('pack','data.json','packed.dls'),('unpack','packed.dls','out.json')]:
            subprocess.check_output([sys.executable,'-I','-B',tool,*args],cwd=root)
        assert json.loads((root/'out.json').read_text())==x
        assert sequence.decode((root/'packed.dls').read_bytes())==x
    print('PASS: 12 distinct encodings, round trips, reproducible scores, portable export')


if __name__=='__main__':
    lock=league.FOLDER/'locked.json'
    policy=json.loads(lock.read_text())['policy']
    check(policy)
    report=json.loads((league.FOLDER/'holdout.json').read_text())
    assert league.summary(report['rows'])==report['summary']
    for row in report['rows'].values():
        for method in ('fixed','random','q7','evolved'):
            item=row['report'][method]
            assert len(item['tried'])==len(item['sizes'])==12
            assert item['size']==min(item['sizes'])
            assert item['winner']==item['tried'][item['sizes'].index(item['size'])]
