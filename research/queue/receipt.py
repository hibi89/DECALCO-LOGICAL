"""Numbered, self-contained inputs to replay a cache search in an offline lab."""
import json
from pathlib import Path
import forge
from cache_audit import reference


def record(source,previous,report):
    numbers={}
    def encode(case):
        if case['domain']!='cache' or case.get('deps'): raise ValueError('문서 보관 전용입니다.')
        return dict(domain='cache',capacity=case['capacity'],fee=case['fee'],
                    items=[numbers.setdefault(x,len(numbers)) for x in case['items']])
    train=[encode(c) for c in source]
    proof=report['evidence']
    test=encode(proof['case'])
    prior=None
    if previous:
        old=previous['evidence']
        prior=dict(case=encode(old['case']),program=old['program'])
    witness=encode(proof['counterexample']) if 'counterexample' in proof else None
    expected=dict(score=report['score'],methods=report['methods'],result=proof['result'],
                  prior_savings=report['prior_savings'],witness=witness,diagnosis=proof.get('diagnosis'))
    return dict(format='numbered-cache-1',seed=report['seed'],train=train,test=test,prior=prior,expected=expected)


def save(packet,path):
    with Path(path).open('x',encoding='utf8') as f:
        json.dump(packet,f,ensure_ascii=False,separators=(',',':'))


def verify(packet):
    import bench
    if packet.get('format')!='numbered-cache-1': raise ValueError('format')
    seed=packet['seed']
    train,test,old=packet['train'],packet['test'],packet['prior']
    if type(seed)!=int or not 0<=seed<=99999999 or not 1<=len(train)<=16: raise ValueError('seed or count')
    for case in train+[test]+([old['case']] if old else []):
        forge.validate(case)
        if case['domain']!='cache' or any(type(x)!=int for x in case['items']): raise ValueError('numbered cache only')
    prior=None
    if old:
        if not forge.valid(old['program']): raise ValueError('program')
        prior=dict(evidence=forge.evidence(old['case'],old['program']))
    result=bench.policy('cache',dict(train=train,test=test),test['fee'],seed,prior)
    result.update(seed=seed)
    expected=record(train,prior,result)
    if json.dumps(packet,sort_keys=True)!=json.dumps(expected,sort_keys=True):
        raise ValueError('입력 또는 계산 결과가 다릅니다.')
    for pool in result['methods'].values():
        for entry in pool:
            total=0
            for c in train:
                args=c['items'],c['capacity']
                total+=reference(*args,None)[0]-reference(*args,entry['expr'])[0]-c['fee']
            if total!=entry['score']: raise ValueError('independent score mismatch')
    return result['score']


if __name__=='__main__':
    import argparse
    import bench
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(json.loads(bench.text_input(args.packet,8000000))),ensure_ascii=False))
