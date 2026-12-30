"""Independent timestamp replay of the full frozen 081 evaluation."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from check_forge import interpret
import forge
import interactions
import online

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'experiments/081'


def independent(case,rule,p,overlap=None):
    c=case['capacity']
    seq=case['items']
    stamps={}
    starts=[]
    actions=[]
    for i,x in enumerate(seq):
        a=seq[max(0,i-2*c):i]
        h=seq[max(0,i-4*c):i]
        flags=[x in a,a.count(x)>1,len(set(a))<=c,x in a[-max(1,c//2):],
               bool(i and seq[i-1]==x),h.count(x)>=3,len(set(a[-c:]))<c,
               x in h and x not in a,a.count(x)>2,len(set(a))>c+1]
        def match(field):
            mask,v=p[field]
            return all(flag==bool(v>>j&1) for j,flag in enumerate(flags) if mask>>j&1)
        if x in stamps: action='hit'
        elif len(stamps)<c or rule is None or interpret(rule,dict(zip(forge.ATOMS,flags))):
            action='store'
        elif p and i-p['gap'] in starts and match('end'):
            action='end'
            if overlap is not None and match('start'): overlap.append(i)
        elif p and match('start'):
            starts.append(i)
            action='start'
        else: action='skip'
        actions.append(action)
        if action=='skip': continue
        if action!='hit' and len(stamps)==c: del stamps[min(stamps,key=stamps.get)]
        stamps[x]=i
    return actions


def audit(case,model,diag):
    costs={}
    overlap=[]
    for name in online.NAMES:
        rule=None if name=='lru' else model['rule']
        p=model['models'].get(name)
        actions=independent(case,rule,p,overlap if name=='linked' else None)
        cache=online.Cache(case['capacity'],rule,p)
        assert actions==[cache.request(x) for x in case['items']]
        assert len(cache.history)<=4*case['capacity'] and len(cache.pending)<=127
        costs[name]=len(actions)-actions.count('hit')+(case['fee'] if rule else 0)
    assert online.compare(case,model)==(costs,actions.count('start'),actions.count('end'))
    off=independent(case,rule,dict(p,gap=0))
    gain=actions.count('hit')-off.count('hit')
    diag['overlap']+=len(overlap)
    diag['timer_gain']+=gain
    diag['improved']+=int(gain>0)
    diag['regressed']+=int(gain<0)
    return costs


def frozen():
    path=OUT/'sources.json'
    if '--freeze' in sys.argv:
        s=json.loads(subprocess.check_output(['git','show','d393edf:state.json'],cwd=ROOT))
        src=[dict(task={k:r['task'][k] for k in ('n','seed','env')},expr=r['expr'],
                  tests=dict(cache=dict(values=r['tests']['cache']['values']))) for r in s['transfer']['history']]
        with path.open('x',encoding='utf8') as f: json.dump(src,f,indent=1)
    return json.loads(path.read_bytes())


def run():
    state={}
    rows=[]
    diagnostics=[]
    refinements=[]
    prior=None
    for row in frozen():
        q=interactions.propose(row,interactions.experiment(row))
        state.update(pairs=dict(pending=q),transfer=dict(history=[row]))
        pending=state.get('online',{}).get('pending')
        online.tick(state)
        book=state['online']
        if pending:
            assert book['last']['question']==pending
            refinements.append(book['last'])
            print('retest',pending['model']['n'],pending['key'],pending['signal'],pending['flag'],
                  pending['gain'],book['last']['records'])
        n=row['task']['n']
        if not book['ready']:
            print(n,'no witness')
            continue
        r=book['history'][-1]
        model=r['model']
        assert online.replay(r)==model
        try: online.replay(dict(r,passed=not r['passed']))
        except ValueError: pass
        else: raise AssertionError('corrupt result')
        assert model['prior']==prior
        prior=book['prior']
        assert model==online.fit(q,row['task']['env'],model['prior'])
        assert online.summary(book)
        totals={k:dict.fromkeys(online.NAMES,0) for k in r['records']}
        diag={k:dict(overlap=0,timer_gain=0,improved=0,regressed=0) for k in r['records']}
        for name,seed,j,case in online.trials(model):
            costs=audit(case,model,diag[name])
            for k,v in costs.items(): totals[name][k]+=v
        for name,v in r['records'].items():
            assert v['costs']==totals[name] and v['count']==48
            assert all(v[k]==x for k,x in diag[name].items())
            diagnostics.append(dict(n=n,setting=name,ends=v['ends'],**diag[name]))
            rows.append(dict(n=n,setting=name,**v['costs'],starts=v['starts'],ends=v['ends'],
                             losses=v['losses'],worst=v['worst'],passed=r['passed']))
            print(n,name,list(v['costs'].values()),v['ends'],v['losses'],flush=True)
    assert rows
    if book.get('pending'): refinements.append(online.retest(book['pending']))
    for item in refinements:
        q=item['question']
        m=q['model']
        base={s:dict.fromkeys((*online.NAMES,'revised'),0) for s in item['records']}
        losses=dict.fromkeys(base,0)
        for name,seed,j,case in online.trials(m,30):
            for k in base[name]:
                rule=None if k=='lru' else m['rule']
                p=q['candidate'] if k=='revised' else m['models'].get(k)
                cost=len(case['items'])-independent(case,rule,p).count('hit')+int(k!='lru')
                if k=='lru': lru=cost
                if k=='revised': losses[name]+=int(cost>lru)
                base[name][k]+=cost
        assert all(v['costs']==base[name] and v['losses']==losses[name] for name,v in item['records'].items())
    follow=OUT/'follow.json'
    if '--follow' in sys.argv:
        with follow.open('x',encoding='utf8') as f: json.dump(refinements,f,indent=1)
        with (OUT/'example.json').open('x',encoding='utf8') as f: json.dump(book['history'][-1],f,indent=1)
    assert json.loads(follow.read_bytes())==refinements
    assert json.loads((OUT/'example.json').read_bytes())==book['history'][-1]
    extra=OUT/'diagnostics.csv'
    if '--diagnose' in sys.argv:
        with extra.open('x',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=diagnostics[0],lineterminator='\n')
            w.writeheader()
            w.writerows(diagnostics)
    with extra.open(encoding='utf8') as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in row.items()} for row in diagnostics]
    path=OUT/'results.csv'
    if '--freeze' in sys.argv:
        with path.open('x',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    with path.open(encoding='utf8') as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in row.items()} for row in rows]
    print('total',{k:sum(row[k] for row in rows) for k in (*online.NAMES,'starts','ends','losses')})


if __name__=='__main__': run()
