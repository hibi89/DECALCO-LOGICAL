"""Freeze static import relationships from the specified commit, then verify 078."""
import ast
import csv
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import planner
from check_worlds import independent,LOCKED,graphs,ROOT
import splice

LAB=ROOT/'078'


def extract():
    archive=subprocess.check_output(['git','archive','--format=zip','3c07564','experiments','research/queue'],cwd=ROOT.parent)
    rows=[]
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        for name in sorted(z.namelist()):
            if not name.endswith('.py'): continue
            tree=ast.parse(z.read(name),filename=name)
            nodes=sorted((n for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))),
                         key=lambda n:(n.lineno,n.col_offset))
            for n in nodes:
                modules=[a.name for a in n.names] if isinstance(n,ast.Import) else [n.module]
                for module in modules:
                    if module: rows.append([name,module.split('.')[0]])
    return rows


def testsets():
    with (LAB/'imports.csv').open(encoding='utf8') as f:
        rows=list(csv.reader(f))[1:]
    for folder in ('experiments','research/queue'):
        tasks=[r for r in rows if r[0].startswith(folder+'/')]
        edges=[[i-1,i] for i in range(1,len(tasks)) if tasks[i-1][0]==tasks[i][0]]
        for cap in (2,4,8,16):
            yield folder,dict(tasks=tasks,deps=edges,window=8,capacity=cap,fee=1)


def verify(inputs):
    for name,data in inputs:
        r=splice.compare(data,LOCKED)
        for key in ('simple','combined'):
            assert independent(data,r[key]['order'])==r[key]['reads']
        assert independent(data,r['order'])+(r['mode']!='fixed')==min(r['costs'].values())
        yield dict(source=name,tasks=len(data['tasks']),capacity=data['capacity'],fixed=r['costs']['fixed'],
                   simple=r['simple']['reads'],combined=r['combined']['reads'],gain=r['gain'],
                   contribution=r['contribution'],pruned=r['simple']['pruned']+r['combined']['pruned'])


def brute():
    data=dict(tasks=[[0,1],[2],[1,3],[0],[4,2],[3],[3],[4,0]],deps=[[1,4]],capacity=2,window=2,fee=1)
    opts={str(i):dict(order=order) for i,order in enumerate((list(range(8)),[1,0,3,2,5,4,7,6]))}
    result=splice.join(data,opts)
    all_orders=([x for j,b in enumerate(bits) for x in opts[str(b)]['order'][2*j:2*j+2]]
                for bits in itertools.product([0,1],repeat=4))
    assert result['reads']==min(independent(data,o) for o in all_orders)
    assert splice.join(data,opts,1)['pruned']>0
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        splice.export(LOCKED,d/'tool.py')
        (d/'case.json').write_text(json.dumps(data))
        cmd=[sys.executable,'-I','-B','tool.py']
        first=subprocess.check_output(cmd+['case.json','--record','log.json'],cwd=d)
        assert first==subprocess.check_output(cmd+['log.json','--replay'],cwd=d)
        assert json.loads(first)['order']==splice.compare(data,LOCKED)['order']


if __name__=='__main__':
    brute()
    if '--freeze' in sys.argv:
        with (LAB/'imports.csv').open('x',encoding='utf8',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows([['source','target']]+extract())
    for src,name in ((graphs(),'development'),(testsets(),'results')):
        rows=list(verify(src))
        path=LAB/(name+'.csv')
        if '--freeze' in sys.argv:
            with path.open('x',encoding='utf8',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
        with path.open(encoding='utf8') as f:
            assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows]
        print(name,'verified')
