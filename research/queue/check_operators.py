"""Paired lineage replay, external interpreter and validation for EXP079."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import operator
import operators
import planner
import worlds
from check_worlds import independent

HERE=Path(__file__).resolve().parents[2]/'experiments'/'079'
OPS=dict(add=operator.add,sub=operator.sub,mul=operator.mul,lo=min,hi=max,gap=lambda a,b:abs(a-b))


def verify(row):
    paired=operators.pools(row['seed']+70,row['operator'])
    assert len(paired)==3 and all(len(x)==12 for x in paired.values())
    assert len({str(rule) for group in paired.values() for rule in group})==36
    for a,b,c in zip(*paired.values()):
        for rule in (a,b,c):
            t=rule[0]
            assert (t[0],t[2],t[1][1][1])==(a[0][0],a[0][2],a[0][1][1][1])
            assert planner.valid_term(t)
            sample={x:i-3 for i,x in enumerate(planner.FIELDS)}
            expected=sample[t[1][1][1]]
            for part in (t[1][1],t[1],t):
                expected=OPS[part[0]](expected,sample[part[2]])
            assert expected==planner.score_term(t,sample)
    for k in paired:
        assert row['winners'][k]==paired[k][row['training'][k]['index']]
    seen=set()
    for block in row['blocks']:
        for i,s in enumerate(block['seeds']):
            case=worlds.make(block['spec'],s)
            key=worlds.fingerprint(case)
            assert key not in seen
            seen.add(key)
            if i>=3:
                for k,policy in row['winners'].items():
                    order=planner.plan(case,policy)['order']
                    assert independent(case,order)==block['reads'][k][i-3]
    assert len(seen)==16


def series(count=4,rounds=7):
    for line in range(count):
        book={}
        parent=None
        for n in range(rounds):
            seed=81000000+line*100000+100*n
            w=worlds.step(book,seed)
            book.update(parent=w['policies'][w['winner']],next=w['next'])
            row=operators.run(w,seed+1000000,parent)
            if row is None:
                yield dict(line=line,n=n,seed=seed,scored=0,reuse='',fixed='',fresh='',passed=False,inherit='')
                continue
            verify(row)
            parent=json.loads(json.dumps(row['next']))
            totals={k:sum(sum(b['reads'][k]) for b in row['blocks']) for k in row['winners']}
            yield dict(line=line,n=n,seed=seed,scored=int(row['inherited']),**totals,
                       passed=row['passed'],inherit=json.dumps(parent,separators=(',',':')))


def regression():
    for value in (['bad','hits','join'],['hi','hits','?'],['hi',0,'hits'],{},False):
        assert not planner.valid_term(value)
    s={'evolution':{'run':'test'}}
    for i in range(2):
        worlds.tick(s)
        prev=s.get('operators',{}).get('next')
        row=operators.tick(s)
        assert row
        if i: assert row['operator']==prev
        s=json.loads(json.dumps(s))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        operators.release(s['operators'],d)
        path=d/'operation-replay.json'
        tool=d/'standalone.py'
        worlds.export(row['winners']['reuse'],tool)
        rec=json.loads(path.read_bytes())
        cmd=[sys.executable,'-I','-B',tool,path,'--replay']
        assert json.loads(subprocess.check_output(cmd))==rec['result']
        rec['result']['policy']=[['unknown','hits','kept']]
        path.write_text(json.dumps(rec))
        assert subprocess.run(cmd,capture_output=True).returncode!=0


if __name__=='__main__':
    if '--write' in sys.argv or '--full' in sys.argv:
        rows=list(series())
        if '--write' in sys.argv:
            with (HERE/'results.csv').open('x',encoding='utf8',newline='') as f:
                wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
                wr.writeheader()
                wr.writerows(rows)
        with (HERE/'results.csv').open(encoding='utf8') as f:
            assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows]
        for j in range(4):
            group=[r for r in rows if r['line']==j and r['scored']]
            print(j,len(group),[sum(r[k] for r in group) for k in ('reuse','fixed','fresh','passed')])
    regression()
    print('operator checks passed')
