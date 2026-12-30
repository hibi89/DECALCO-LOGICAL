"""Blind-column discovery, guard induction and independent unseen grid checks."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import relation

ROOT = Path(__file__).resolve().parents[2]/'experiments'


def walk(w,h,k):
    # Independent coordinate-set implementation of the published EXP-067 experiment.
    p = (0,0)
    dx,dy = 0,1
    visited = set()
    cells = {}
    for step in range(1,12*w*h+1):
        if step==h+1:
            cells[k,0]=cells[w-1,0]=2
        visited.add(p)
        if len(visited)==w*h: return step
        v=cells.get(p,0)
        if v==1: dx,dy=dy,-dx
        if v==2: dx,dy=-dy,dx
        cells[p]=(v+1)%4
        p=((p[0]+dx)%w,(p[1]+dy)%h)
    return None


def learn():
    source = relation.load(ROOT/'067/results.csv')
    reports = relation.discover(source)
    fit = next(r for r in reports if r['target']=='finish')
    assert fit['test']==32 and fit['errors']==0
    with (ROOT/'066/results.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    observed = [({k:int(r[k]) for k in ('w','h','k')},int(r['observed_or_timeout']))
                for r in rows if r['observed_or_timeout'].isdigit()]
    model,errors = relation.boundary(fit['model'],observed)
    assert not errors
    assert not any(relation.admitted(model,{key:int(r[key]) for key in ('w','h','k')})
                   for r in rows if not r['observed_or_timeout'].isdigit())
    print(fit['formula'],model['guard'],len(observed),'skipped',len(rows)-len(observed))
    return model


def challenge(model):
    known = set()
    for folder in ('066','067'):
        with (ROOT/folder/'results.csv').open(encoding='utf8') as f:
            known.update((int(x['w']),int(x['h'])) for x in csv.DictReader(f))
    counts = dict(accepted=0,incorrect=0,refused=0,missed=0,timeouts=0)
    for w in (17,18,23,30,31,40):
        for h in (12,13,14,15,16,17,18,21):
            if (w,h) in known: continue
            for k in range(6,w-4):
                row = dict(w=w,h=h,k=k)
                actual = walk(**row)
                ok = relation.admitted(model,row)
                if actual is None:
                    counts['timeouts']+=1
                    if ok: raise AssertionError('admitted timeout')
                    continue
                equal = relation.predict(model,row)==actual
                if ok:
                    counts['accepted']+=1
                    counts['incorrect']+=int(not equal)
                else:
                    counts['refused']+=1
                    counts['missed']+=int(equal)
    print(counts)
    assert counts['accepted'] and counts['refused'] and counts['incorrect']==0


def check():
    model = learn()
    challenge(model)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/'grid_rule.py'
        path = Path(tmp)/'input.json'
        relation.export(model,out)
        for row in [dict(w=23,h=17,k=11),dict(w=23,h=17,k=8),dict(w=23,h=14,k=11)]:
            path.write_text(json.dumps(row),encoding='utf8')
            got = json.loads(subprocess.check_output([sys.executable,'-I','-B','-X','utf8',out,path]))
            assert got['estimate']==(walk(**row) if relation.admitted(model,row) else None)
    return model


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--export',type=Path)
    parser.add_argument('--html',type=Path)
    args = parser.parse_args()
    model = check()
    if args.export:
        if args.export.exists(): raise ValueError('choose a new filename')
        relation.export(model,args.export)
    if args.html:
        if args.html.exists(): raise ValueError('choose a new filename')
        template = Path(__file__).with_name('grid_tool.tpl').read_text(encoding='utf8')
        encoded = json.dumps(model).replace('<',r'\u003c')
        args.html.write_text(template.replace('__MODEL__',encoded),encoding='utf8')
