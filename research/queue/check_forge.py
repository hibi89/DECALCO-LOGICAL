"""Recompute results with separate simulators and a standalone clean process."""
import json
import random
import subprocess
import sys
import tempfile
from collections import OrderedDict
from pathlib import Path

import forge
import transfer
import adapt


def reference(items,c,expr):
    cache = OrderedDict()
    misses = []
    for i,x in enumerate(items):
        if x in cache:
            cache.move_to_end(x)
            continue
        misses.append(i)
        if len(cache)==c:
            if expr is not None:
                tail = items[max(0,i-2*c):i]
                full = items[max(0,i-4*c):i]
                freq = tail.count(x)
                values = [freq>0,freq>1,len(set(tail))<=c,
                          x in items[max(0,i-max(1,c//2)):i],i>0 and items[i-1]==x,
                          full.count(x)>=3,len(set(items[max(0,i-c):i]))<c,
                          x in full and not freq,freq>=3,len(set(tail))>c+1]
                if not interpret(expr,dict(zip(forge.ATOMS,values))): continue
            cache.popitem(last=False)
        cache[x] = True
    return len(misses),misses


def interpret(expr,flags):
    if isinstance(expr,str): return flags[expr]
    op,l,r = expr
    index = 2*int(interpret(l,flags))+int(interpret(r,flags))
    return dict(and_='0001',or_='0111',xor_='0110',unless_='0010')[op+'_'][index]=='1'


def verify(case,expr):
    result = forge.compare(forge.prepare(case),expr,True)
    assert result['final']==min(result['base'],result['trial']+result['marks']+case['fee'])
    if case['domain']=='order':
        ids = result['trace']
        assert sorted(ids)==list(range(len(case['items'])))
        assert all(ids.index(a)<ids.index(b) for a,b in case.get('deps',[]))
        seq = [case['items'][i] for i in ids]
        assert result['final']==1+sum(x!=y for x,y in zip(seq,seq[1:]))+case['fee']*(result['chosen']=='rule')
    else:
        a,b,writes = forge.requests(case)
        old,_ = reference(a,case['capacity'],None)
        new,_ = reference(b,case['capacity'],None)
        assert result['base']==min(old,new+writes)
        route = b if new+writes<old else a
        assert result['trial']==reference(route,case['capacity'],expr)[0]
    return result


def check():
    assert [len(x) for x in forge.grid(81,81)[:2]]==[6722,6718]
    assert len(forge.grid(81,81,1)[1])==6724
    for w,h in [(13,17),(17,13),(41,81)]:
        a,b,_ = forge.grid(w,h)
        assert len(a)==w*h+2*max(w,h)-1 and len(b)==w*h+2*min(w,h)-5
    for method in transfer.METHODS:
        rules = forge.generate(101,['repeat','near','hot','quiet'],method,12)
        for domain in forge.DOMAINS:
            for j,case in enumerate(transfer.cases(1234,domain)):
                verify(case,rules[j])
    state = dict(total=0,history=[],credit=dict.fromkeys(transfer.METHODS,0))
    target = dict(environments=[[5,8]],target='switch')
    first = transfer.advance(state,target)
    old = json.loads(json.dumps(state))
    second = transfer.advance(state,target)
    assert second==transfer.advance(old,target)
    assert second['task']['bonus_method'] in transfer.METHODS
    assert len(second['training']['bonus'])==6
    assert first['failure'] and forge.compare(forge.prepare(first['failure']),first['expr'])<0
    adapted = adapt.assess('pair',12000010,3,4)
    for i,results in enumerate(adapted['checks'],1):
        assert results['pair']==results['direct']
        assert not adapt.guard(dict(results,adapted=results['pair']))
        for p in adapt.dataset(12000010+i,3,4,i==2):
            verify(p[0],adapted['selected'])
    case = dict(domain='order',items=['X','Y','X'],capacity=3,fee=0,deps=[[1,2]])
    assert verify(case,'recent')['chosen']=='baseline'
    for edge in ([[2,0]], [[3,4]], [[0,0]]):
        try: forge.prepare(dict(case,deps=edge))
        except ValueError: pass
        else: raise AssertionError('invalid dependencies accepted')
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        tool = path/'solo.py'
        data = path/'data.json'
        record = path/'record.json'
        inputs = dict(domain='cache',capacity=3,fee=0,items=['secret-X','B','C','D','secret-X','B','C']*12)
        data.write_text(json.dumps(dict(train=[inputs],test=dict(inputs,items=['A','B','C','Q','A','B','C']*10))))
        def call(script,*args,ok=True):
            p = subprocess.run([sys.executable,'-I','-B',str(script),str(data),*args],
                               cwd=path,capture_output=True,text=True)
            assert (p.returncode==0)==ok,p.stderr
            if ok: return json.loads(p.stdout)
        lab = Path(forge.__file__).resolve()
        initial = call(lab,'--export',tool,'--record',record)
        assert 'secret-X' not in tool.read_text(encoding='utf8')
        data.write_bytes(record.read_bytes())
        assert call(tool,'--replay')==initial['result']
        changed = json.loads(data.read_text())
        changed['result']['base']+=1
        data.write_text(json.dumps(changed))
        call(tool,'--replay',ok=False)
        for domain in forge.DOMAINS:
            sample = transfer.cases(4321,domain)[0]
            data.write_text(json.dumps(sample))
            assert call(tool)['result']==verify(sample,initial['program'])
        data.write_text(json.dumps(dict(inputs,fee=100)))
        assert call(tool)['result']['chosen']=='baseline'
    print('PASS: grid, reference misses, order, evolution, export, replay, tamper, fallback')


if __name__=='__main__': check()
