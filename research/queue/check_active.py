"""Independent move replay and a regression for sample success with global failure."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import active_lab as lab
import choice


def check(full=False):
    data,_=lab.archive()
    for p,v in data.items():
        assert lab.costs(p,v,11,16)==lab.reference(*p,11,16)
    r=lab.step({'history':[]},7600000)
    assert r['trial_passed'] and r['checks']['guided']['misses']==98
    assert r['passed'] and r['audit']['misses']==0
    assert r['checks']['guided']['failure']['point']==[2,4]
    assert len(r['active'])==len(r['random'])==8
    assert len({tuple(sorted(p)) for b in r['blocks'] for p in b['points']})==32
    with tempfile.TemporaryDirectory() as td:
        tool=Path(td)/'route_adviser.py'
        lab.release({'history':[dict(r,passed=False)]},Path(td))
        assert not tool.exists()
        lab.release({'history':[r]},Path(td))
        out=subprocess.check_output([sys.executable,'-I','-B',tool,'2','4'])
        assert json.loads(out)['cost']==47
        try: choice.report(r,101,3)
        except ValueError: pass
        else: raise AssertionError('accepted unsupported dimensions')
    dims=range(2,101) if full else (2,3,4,11,32,81,100)
    for w in dims:
        for h in dims:
            out=choice.report(r,w,h)
            assert out['costs']==lab.reference(w,h,*r['price_pair']),(w,h)
            if full:
                assert {a:choice.replay(a,w,h,3,9)['cost'] for a in ('sparse','direct')}=={
                    a:lab.reference(w,h,3,9)[a] for a in ('sparse','direct')}
    print('checked',len(dims)**2,'shapes, archived',len(data),'rows')


if __name__=='__main__': check('--full' in sys.argv)
