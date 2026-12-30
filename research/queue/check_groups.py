"""Failure injection against disposable fixtures, never the production ledger."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch
import groups
import cadence


def test_worker():
    with tempfile.TemporaryDirectory() as td:
        base=Path(td)
        (base/'groups.py').write_bytes(Path(groups.__file__).read_bytes())
        mod=base/'mine.py'
        state=dict(evolution={},mine={'counter':1})
        # Use the same child launcher with disposable modules at the location of its entry point.
        with patch.object(groups,'__file__',str(base/'groups.py')):
            code="""def tick(state):
    state['mine']['counter']+=1
def summary(book): return ['ok']
def release(book,dest):
    (dest/'series_tool.py').write_text('answer=42')
"""
            mod.write_text(code+"    raise ValueError('fixture file contents')\n")
            fail=groups.isolated('series',state)
            assert fail['error']=='ValueError' and 'files' not in fail and 'fixture' not in str(fail)
            assert state['mine']=={'counter':1}
            mod.write_text(code+"    (dest/'unexpected.py').write_text('unexpected')\n")
            try: groups.isolated('series',state)
            except ValueError: pass
            else: raise AssertionError('unexpected artifact accepted')
            mod.write_text(code+"    (dest/'series_tool.py').write_text('invalid =')\n")
            try: groups.isolated('series',state)
            except SyntaxError: pass
            else: raise AssertionError('invalid Python accepted')
            mod.write_text("import time\ntime.sleep(20)\n")
            try: groups.isolated('series',state,timeout=.5)
            except subprocess.TimeoutExpired: pass
            else: raise AssertionError('deadline failed')
            mod.write_text(code)
            ok=groups.isolated('series',state)
            assert ok['files']=={'series_tool.py':b'answer=42'} and ok['books']['mine']['counter']==2


def test_recovery():
    state=dict(evolution={'history':[dict(sha='first')],'run':'offline'},mine={'total':1})
    calls=[]
    def fake(name,state):
        if name=='series':
            calls.append(state['health']['batch'])
            if len(calls) in (1,2,4,5):
                return dict(error='ValueError',source='mine',line=13)
        return dict(books={k:dict(total=state.get(k,{}).get('total',0)+1) for k in groups.GROUPS[name]},
                    sections={k:['ok'] for k in groups.GROUPS[name]},files={name:b'ok'})
    with patch.object(groups,'isolated',fake),redirect_stdout(io.StringIO()):
        for i in range(1,12):
            if i==11: state['evolution']['history'][0]['sha']='fix'
            p,f=groups.advance(state)
            assert state['operators']['total']==i and state['transfer']['total']==i
            assert ('series' in f)==('mine' in p)==(i in (8,11))
            assert state['mine']['total']==1+(i>=8)+(i>=11)
            state=json.loads(json.dumps(state))
    assert calls==[1,2,8,9,10,11] and len(state['health']['incidents'])==4
    assert all(v['status']=='ok' for v in state['health']['groups'].values())
    hour='2026-12-30T23'
    cadence.record(state,'schedule',hour)
    cadence.record(state,'push',hour)
    assert not cadence.due(state,'schedule',hour) and cadence.due(state,'schedule','2026-12-31T00')
    assert cadence.due(state,'workflow_dispatch',hour) and state['cadence']['count']==1


if __name__=='__main__':
    test_worker()
    test_recovery()
    print('isolated failures, timeout, cleanup, retry, revision and clock checks passed')
