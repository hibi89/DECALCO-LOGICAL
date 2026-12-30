"""EXP077. Rebuild and audit a frozen transfer run on two public graphs."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import worlds
import planner

ROOT=Path(__file__).resolve().parents[2]/'experiments'
LOCKED=['hits','resident','rare','early']


def graphs():
    for path in ('043-044/ranks.csv','049/edges.csv'):
        with (ROOT/path).open(encoding='utf-8-sig') as f:
            tasks=[[r['source'],r['target']] for r in csv.DictReader(f) if r.get('method','plain')=='plain']
        deps=[]
        last={}
        for j,(a,b) in enumerate(tasks):
            if a in last: deps.append([last[a],j])
            last[a]=j
        for c in (2,4,8,16):
            yield path,dict(tasks=tasks,deps=deps,capacity=c,window=8,fee=1)


def independent(case,order):
    # Explicit last-use timestamps, no recency list or OrderedDict.
    tasks=case['tasks']
    assert len(order)==len(tasks) and set(order)==set(range(len(tasks)))
    seen=set()
    times={}
    misses=t=0
    for pos,i in enumerate(order):
        assert pos//case['window']==i//case['window']
        assert all(a in seen for a,b in case['deps'] if b==i)
        for x in tasks[i]:
            t+=1
            if x not in times:
                misses+=1
                if len(times)==case['capacity']: del times[min(times,key=times.get)]
            times[x]=t
        seen.add(i)
    return misses


def transfer():
    rows=[]
    for path,case in graphs():
        res=planner.decide(case,LOCKED)
        for name,rule in dict(planner.BASES,generated=LOCKED).items():
            order=planner.plan(case,rule)['order']
            assert independent(case,order)+(name=='generated')==res['costs'][name]
        assert independent(case,res['order'])+(res['chosen']=='generated')==min(res['costs'].values())
        rows.append(dict(path=path,n=res['processed'],capacity=case['capacity'],
                         **res['costs'],net=res['net'],chosen=res['chosen']))
    return rows


def development():
    book={}
    winners=[]
    for i in range(8):
        r=worlds.step(book,7700000+100*i)
        book.update(parent=r['policies'][r['winner']],next=r['next'])
        winners.append(r['passed'])
    assert book['parent']==LOCKED and not any(winners)


def check():
    state={'evolution':{'run':'check'}}
    r=worlds.tick(state)
    s=json.loads(json.dumps(state))
    nxt=worlds.tick(s)
    assert nxt['policies']['parent']==r['policies'][r['winner']]
    for row in (r,nxt):
        keys=set()
        assert len(row['blocks'])==2 and row['blocks'][0]['spec']['source']!=row['blocks'][1]['spec']['source']
        for b in [dict(spec=row['spec'],seeds=row['training_seeds'])]+row['blocks']:
            for seed in b['seeds']:
                data=worlds.make(b['spec'],seed)
                key=worlds.fingerprint(data)
                assert key not in keys
                keys.add(key)
        assert len(keys)==11
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        worlds.release(state['worlds'],root)
        tool=root/'test.py'
        worlds.export(LOCKED,tool)
        rec=root/'plan-replay.json'
        def replay():
            return subprocess.run([sys.executable,'-I','-B',tool,rec,'--replay'],capture_output=True)
        original=json.loads(rec.read_bytes())
        assert json.loads(replay().stdout)==original['result']
        original['result']['net']+=1
        rec.write_text(json.dumps(original))
        assert replay().returncode!=0
    case=dict(tasks=[[1,2],[2,1],[3,1]],window=2,capacity=1,fee=100,deps=[[0,1]])
    assert planner.decide(case,LOCKED)['chosen']!='generated'
    for order in ([1,0,2],[0,2,1],[0,0,2]):
        try: planner.audit(case,order)
        except ValueError: pass
        else: raise AssertionError('illegal schedule')
    rows=transfer()
    assert len(rows)==8
    return rows


if __name__=='__main__':
    if '--development' in sys.argv: development()
    rows=check()
    if '--write' in sys.argv:
        with (ROOT/'077/results.csv').open('x',encoding='utf8',newline='') as f:
            out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            out.writeheader()
            out.writerows(rows)
    with (ROOT/'077/results.csv').open(encoding='utf8') as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows]
    print('077 matched')
