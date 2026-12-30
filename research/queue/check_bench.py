"""Check the actual deliverable in a clean directory with no source checkout on sys.path."""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import package_lab

CHECK = """
import sys, json, time, subprocess
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import bench, run_lab, forge
import trace_lab
def run(*args):
    return subprocess.run([sys.executable,'-B','-X','utf8',*args],check=True,capture_output=True)
g=json.loads(Path('examples/history.json').read_bytes())
trace=trace_lab.research(g,8,1)
assert trace['rows']['learn']['realized']==47
assert trace['rows']['uniform']['test']==48 and not trace['rows']['uniform']['accepted']
Path('numbered-trace.json').write_text(json.dumps(trace))
import explain_rule,reduction
proof=explain_rule.analysis(trace,'learn')
assert reduction.size(proof['original'])==6 and reduction.size(proof['safe'])==2
assert proof['challenge']['chain']['first']['original']==20
assert proof['challenge']['chain']['first']['alternative']==19
run('trace_lab.py','numbered-trace.json','--replay','--explain')
run('trace_lab.py','numbered-trace.json','--replay','--export','trace-tool.py')
import runpy
assert runpy.run_path('trace-tool.py')['RULE']==proof['safe']
last=trace_lab.split(g,8,1)[2]['items']
Path('held.txt').write_text(chr(10).join(map(str,last)))
observed=json.loads(run('-I','trace-tool.py','held.txt').stdout)
assert observed['cost']==132 and observed['processed']==184 and observed['chosen']=='rule'
for opt,v,reason in [('--capacity','4','outside_capacity'),('--fee','2','over_budget')]:
    report=json.loads(run('-I','trace-tool.py','held.txt',opt,v).stdout)
    assert report['chosen']=='LRU' and report['reason']==reason and report['trial'] is None
Path('short.txt').write_text(chr(10).join(['HIDDEN_NAME']*20))
assert json.loads(run('-I','trace-tool.py','short.txt').stdout)['reason']=='no_saving'
run('trace_lab.py','short.txt','--record','short.json')
assert 'HIDDEN_NAME' not in Path('short.json').read_text()
try: trace_lab.export(trace,'uniform',Path('rejected.py'))
except ValueError: pass
else: raise AssertionError('rejected rule exported')
assert not Path('rejected.py').exists()
trace['rows']['learn']['test']+=1
try: trace_lab.verify(trace)
except ValueError: pass
else: raise AssertionError('changed trace accepted')
for d in bench.LABELS:
    r=bench.conduct(d,*run_lab.samples(d),0,87)
    print(d,r['score']['accepted'],r['score']['base'],r['score']['trial'],flush=True)
    if d in ('cache','table','sequence','formula'): assert r['score']['accepted']
    if r['score']['accepted']:
        tool=Path('export_'+d+'.py')
        bench.save(r,tool)
        try: bench.save(r,tool)
        except ValueError: pass
        else: raise AssertionError('overwrote tool')
        if d in ('table','sequence'):
            src=run_lab.samples(d)[1]
            dest=Path('out'+src.suffix)
            run('-I',tool,'pack',src,d+'.bin')
            run('-I',tool,'unpack',d+'.bin',dest)
            if d=='table': assert src.read_bytes()==dest.read_bytes()
            else: assert json.loads(src.read_bytes())==json.loads(dest.read_bytes())
        if d=='formula':
            print(r['score']['rule'])
            run('-I',tool,'examples/row.json')
run('run_lab.py','cache','--test','examples/loss.json','--record','loss.json','--packet','numbered-loss.json')
assert not json.loads(run('receipt.py','numbered-loss.json').stdout)['accepted']
assert 'NEW' not in Path('numbered-loss.json').read_text()
old=json.loads(Path('loss.json').read_bytes())
assert old['evidence']['result']['saving']<0
run('run_lab.py','cache','--feedback','loss.json','--record','repair.json','--export','repair.py','--packet','numbered.json')
new=json.loads(Path('repair.json').read_bytes())
assert json.loads(run('receipt.py','numbered.json').stdout)==new['score']
assert new['reuse']['simulated']<new['reuse']['required']
import receipt
packet=json.loads(Path('numbered.json').read_bytes())
packet['expected']['methods']['random'][0]['score']+=1
try: receipt.verify(packet)
except ValueError: pass
else: raise AssertionError('changed candidate accepted')
try: receipt.save(packet,'numbered.json')
except FileExistsError: pass
else: raise AssertionError('overwrote numbered record')
try: bench.policy('cache',dict(train=[dict(packet['test'],extra='ignored')],test=packet['test']),1,87)
except ValueError: pass
else: raise AssertionError('metadata bypass')
assert len(new['prior_savings'])==2 and min(new['prior_savings'])>=0
assert forge.replay(new['evidence'])['saving']>0
print('feedback',new['prior_savings'],new['score'])
run('-I','repair.py','examples/cache.json','--record','proof.json')
run('make_questions.py','session','--rounds','2')
run('make_questions.py','split','--rounds','1')
run('make_questions.py','split','--resume','--rounds','1')
for item in Path('session/2').iterdir():
    assert item.read_bytes()==(Path('split/2')/item.name).read_bytes(),item
run('planner.py','session/2/operation-replay.json','--replay')
run('try_rule.py','session','examples/tasks.json','--record','probe.json')
run('planner.py','probe.json','--replay')
Path('split/2/operation.json').write_text('null')
try: run('make_questions.py','split','--resume','--rounds','1')
except subprocess.CalledProcessError: pass
else: raise AssertionError('changed record accepted')
assert not Path('split/3').exists()
run('planner.py','session/1/plan-replay.json','--replay')
run('planner.py','session/2/plan-replay.json','--replay')
first=json.loads(Path('session/1/question.json').read_bytes())
second=json.loads(Path('session/2/question.json').read_bytes())
assert second['policies']['parent']==first['policies'][first.get('parent_override',first['winner'])]
demo=run('-I','research_planner.py','examples/tasks.json','--record','task-record.json')
assert json.loads(demo.stdout)['costs']==dict(fixed=221,simple=220,combined=218)
assert run('-I','research_planner.py','task-record.json','--replay').stdout==demo.stdout
train,test=run_lab.samples('cache')
try: bench.conduct('cache',train,Path('examples/loss.json'),3,87,Path('loss.json'))
except ValueError: pass
else: raise AssertionError('reused loss')
old['evidence']['result']['saving']-=1
Path('bad.json').write_text(json.dumps(old))
try: bench.conduct('cache',train,test,0,87,Path('bad.json'))
except ValueError: pass
else: raise AssertionError('bad proof')
if '--ui' in sys.argv:
    import tkinter as tk,runpy
    root=tk.Tk()
    root.withdraw()
    studio=runpy.run_path('studio.pyw')['Studio'](root)
    view=studio.trace()
    view.win.withdraw()
    for kind,path in [('sample',None),('replay',Path('numbered-trace.json')),('text',Path('short.txt'))]:
        view.start(kind,path)
        while view.busy:
            root.update()
            time.sleep(.01)
        assert view.ready and len(view.table.get_children())==7
        assert str(view.proof['state'])=='normal'
        proof_win=view.explain()
        proof_win.withdraw()
        proof_win.destroy()
        assert (str(view.tool['state'])=='normal')==(kind!='text')
        view.table.selection_set('uniform')
        view.selected()
        assert str(view.tool['state'])=='disabled'
        view.fee.set('1')
        assert not view.ready
        assert str(view.proof['state'])=='disabled'
    view.win.destroy()
    for d in bench.LABELS:
        studio.select(d)
        studio.run()
        while studio.busy:
            root.update()
            time.sleep(.01)
        assert studio.report['domain']==d and studio.record['state']=='normal'
        assert (studio.numbered['state']=='normal')==(d=='cache')
        if d=='cache': assert receipt.verify(studio.packet)==studio.report['score']
        assert (studio.export['state']=='normal')==studio.report['score']['accepted']
    pane=studio.research()
    pane.win.withdraw()
    pane.count.set('1')
    for resume in (False,True):
        pane.start(Path('ui-session'),resume)
        while pane.running:
            root.update()
            time.sleep(.01)
    assert Path('ui-session/2/operation.json').read_bytes()==Path('session/2/operation.json').read_bytes()
    assert pane.again['state']=='normal'
    pane.start(Path('ui-session'),False,Path('examples/tasks.json'))
    while pane.running:
        root.update()
        time.sleep(.01)
    assert pane.payload==json.loads(Path('probe.json').read_bytes()) and pane.save['state']=='normal'
    pane.close()
    root.destroy()
    print('hidden UI passed')
"""

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        temp=Path(td)
        out=Path(sys.argv[sys.argv.index('--deliver')+1]) if '--deliver' in sys.argv else temp/'Lab'
        with zipfile.ZipFile(package_lab.archive(package_lab.build(out))) as z:
            z.extractall(temp/'clean')
        subprocess.run([sys.executable,'-I','-B','-X','utf8','-c',CHECK,*sys.argv[1:]],
                       cwd=temp/'clean'/out.name,check=True,timeout=220)
