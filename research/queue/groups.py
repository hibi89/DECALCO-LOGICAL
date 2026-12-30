"""Bounded, atomic research groups. Only fixed modules and artifact names are accepted."""
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

# An entry owns every book it can mutate. Shared parent feedback stays in the same group.
GROUPS={
    'rules':('transfer','repair','invent','adapt','pairs','online','reuse'),
    'series':('mine',),
    'tables':('tables','codec'),
    'search':('arena',),
    'routes':('active',),
    'tasks':('worlds','recombine','operators'),
    'allocation':('allocator','reduction','witness'),
}
LABELS=dict(rules='Q4·5·6·11·16·17·18',series='Q7',tables='Q8·9',search='Q10',routes='Q12',tasks='Q13·14·15',allocation='Q19·20·21')
FILES={
    'rules':{'rule.py','counterexample.json','order_candidate.py','loss-record.json','online-replay.json'},
    'series':{'series_tool.py'},
    'tables':{'table_candidate.py'},
    'search':{'accepted_search.py','experimental_search.py'},
    'routes':{'route_adviser.py'},
    'allocation':{'allocation.json','research_candidate.py','reduction.json','witness.json'},
    'tasks':{'operation-replay.json','learned_priority.py','window_planner.py',
             'window_plan.json','plan-replay.json','task_planner.py'},
}
ORDER=('transfer','invent','adapt','mine','tables','codec','arena','repair','active','worlds','recombine','operators','pairs','online','reuse','allocator','reduction','witness')
MODULES=dict(active='active_lab',codec='codec_lab',pairs='interactions')
TIMEOUT=60


def module(key):
    if key not in ORDER: raise ValueError('unregistered experiment')
    return importlib.import_module(MODULES.get(key,key))


def render(state,keys):
    return {k:module(k).summary(state[k]) for k in keys if k in state}


def worker(name,state,dest):
    keys=GROUPS[name]
    for k in keys:
        module(k).tick(state)
    sections=render(state,keys)
    for k in keys:
        release=getattr(module(k),'release',None)
        if release: release(state[k],dest)
    if name=='rules':
        import forge
        probe=state['transfer']['history'][-1]
        forge.export(probe['expr'],dest/'rule.py')
        if state['adapt']['history'][-1]['passed']:
            forge.export(state['adapt']['history'][-1]['selected'],dest/'order_candidate.py')
        if probe['failure']:
            (dest/'counterexample.json').write_text(json.dumps(probe['failure']),encoding='utf8')
    return dict(books={k:state[k] for k in keys},sections=sections)


def isolated(name,state,timeout=TIMEOUT):
    subset={k:state[k] for k in ('evolution',*GROUPS[name]) if k in state}
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)
        result=subprocess.run([sys.executable,'-I','-B','-X','utf8',str(Path(__file__).resolve()),name],
                              cwd=dest,input=json.dumps(subset).encode(),capture_output=True,timeout=timeout)
        if result.returncode:
            raise RuntimeError('worker exit')
        reply=json.loads(result.stdout)
        if 'error' in reply: return reply
        keys=set(GROUPS[name])
        if set(reply['books'])!=keys or set(reply['sections'])!=keys: raise ValueError('missing book')
        for k,lines in reply['sections'].items():
            if type(lines)!=list or not all(type(s)==str for s in lines): raise ValueError('invalid summary')
        files={}
        for p in dest.iterdir():
            if p.name not in FILES[name] or p.is_symlink() or not p.is_file() or p.stat().st_size>3000000:
                raise ValueError('unexpected output')
            content=p.read_bytes()
            if p.suffix=='.py': compile(content,p.name,'exec')
            else: json.loads(content)
            files[p.name]=content
        return dict(reply,files=files)


def failure(exc):
    frame=exc.__traceback__
    while frame.tb_next: frame=frame.tb_next
    source=Path(frame.tb_frame.f_code.co_filename).stem
    if source not in set(ORDER)|set(MODULES.values())|{'groups','forge','planner','sequence','relation','splice'}:
        source='other'
    return dict(error=type(exc).__name__,source=source,line=frame.tb_lineno)


def advance(state):
    evolution=state['evolution']
    run=evolution['run']
    revision=evolution['history'][-1]['sha']
    health=state.setdefault('health',dict(batch=0,groups={},incidents=[]))
    health['batch']+=1
    batch=health['batch']
    parts,files={},{}
    for name in GROUPS:
        old=health['groups'].get(name,{})
        if revision==old.get('revision') and batch<old.get('retry',0):
            old['status']='waiting'
            continue
        try:
            reply=isolated(name,state)
        except (OSError,ValueError,RuntimeError,SyntaxError,subprocess.TimeoutExpired) as exc:
            reply=failure(exc)
        if 'error' in reply:
            sig=(reply['error'],reply['source'],reply['line'])
            count=1
            if revision==old.get('revision') and all(old.get(k)==v for k,v in reply.items()):
                count+=old['count']
            entry=dict(reply,status='failed',run=run,revision=revision,count=count,
                       retry=batch+(6 if count>=2 else 1))
            health['groups'][name]=entry
            health['incidents']=(health['incidents']+[dict(entry,group=name)])[-24:]
            print('::warning::Research group held',name,*sig,flush=True)
            continue
        state.update(reply['books'])
        parts.update(reply['sections'])
        files.update(reply['files'])
        health['groups'][name]=dict(status='ok',run=run,revision=revision)
    return parts,files


def summary(state):
    health=state.get('health')
    if not health: return []
    held=[(k,r) for k,r in health['groups'].items() if r['status']!='ok']
    lines=[f"연구 묶음 {len(GROUPS)-len(held)}/{len(GROUPS)}개 완료 · 이번 보류 {len(held)}개"]
    for name,r in held:
        wait=r['retry']-health['batch']
        lines.append(f"- {LABELS[name]} 보류 · {r['error']} ({r['source']} {r['line']}행) · {wait}회 뒤 재시도")
    if held: lines.append('보류한 묶음의 이전 기록은 state.json에만 보존하며 이번 결과와 도구에서 제외한다.')
    return lines+['']


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    try:
        report=worker(sys.argv[1],json.loads(sys.stdin.buffer.read()),Path.cwd())
        text=json.dumps(report,allow_nan=False)
    except Exception as exc:
        text=json.dumps(failure(exc))
    print(text)
