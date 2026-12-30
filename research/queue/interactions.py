"""Q16: replay skipped admissions singly and in pairs, with the stream held fixed."""
from itertools import combinations
import forge
import transfer


def scan(case,rule,frozen=None):
    c=case['capacity']
    seq=case['items']
    if len(seq)>128 or case['domain']!='cache': raise ValueError('bounded cache traces only')
    admissions=[forge.truth(rule,forge.signals(seq[max(0,i-4*c):i],x,c)) for i,x in enumerate(seq)]
    def visits(a=-1,b=-1):
        misses=forced=0
        skipped=[]
        cache=[]
        for i,x in enumerate(seq):
            if x in cache: cache.remove(x)
            else:
                misses+=1
                if len(cache)==c:
                    if not admissions[i]:
                        if i==a or i==b: forced+=1
                        else:
                            if a<0: skipped.append(i)
                            continue
                    cache.pop(0)
            cache.append(x)
        return misses,forced,skipped
    reads,_,skipped=visits()
    if reads!=forge.execute(case,seq,rule)[0]: raise ValueError('base mismatch')
    delta={i:reads-visits(i)[0] for i in skipped}
    result=dict(reads=reads,lru=forge.execute(case,seq,None)[0],skips=len(skipped),singles=max(delta.values(),default=0),
                pairs=0,linked=0,first=None,held=None)
    def effect(i,j):
        v,n,_=visits(i,j)
        if n!=2: return None
        gain=reads-v
        return dict(positions=[i,j],alone=[delta[i],delta[j]],gain=gain,
                    linked=gain>0 and max(delta[i],delta[j])<=0)
    for i,j in combinations(skipped,2):
        pair=effect(i,j)
        if not pair: continue
        result['pairs']+=1
        if pair['linked']:
            result['linked']+=1
            if not result['first']: result['first']=pair
    if frozen and all(i in delta for i in frozen):
        result['held']=effect(*frozen)
    return result


def sample(row):
    task=row['task']
    shift,scan_len=task['env']
    n=task['n']
    rule=row['expr']
    values=row['tests']['cache']['values']
    index=values.index(min(values))
    variants=[(task['seed']+20,shift,scan_len),(80000000+100*n,shift,scan_len),
              (80000001+100*n,1+shift%8,1+scan_len%10)]
    out=[]
    for seed,s,k in variants:
        case=transfer.cases(seed,'cache',s,k)[index]
        case['fee']=0
        if not out:
            cost=forge.compare(forge.prepare(case),rule)
            if cost!=min(values)+1: raise ValueError('source replay mismatch')
            if cost>=0: return []
        out.append(case)
    return out


def experiment(row):
    cases=sample(row)
    if not cases: return None
    rule=row['expr']
    first=scan(cases[0],rule)
    fixed=first['first']['positions'] if first['first'] else None
    checks=[scan(case,rule,fixed) for case in cases[1:]]
    return dict(n=row['task']['n'],rule=rule,original=first,same=checks[0],changed=checks[1])


def propose(row,result):
    if not result: return None
    # Select a witness or, if none exists, the largest unsuccessful search.
    names=('original','same','changed')
    i=max(range(3),key=lambda i:(result[names[i]]['linked'],result[names[i]]['pairs']))
    source=names[i]
    witness=result[source]['first']
    case=sample(row)[i]
    return dict(n=result['n'],source=source,case=case,rule=row['expr'],
                positions=witness['positions'] if witness else None,
                capacities=[case['capacity']-1,case['capacity']+1])


def follow(q):
    # Never change document order, identities or the program during this test.
    checks=[]
    for c in q['capacities']:
        res=scan(dict(q['case'],capacity=c),q['rule'],q['positions'])
        checks.append(dict(capacity=c,reads=res['reads'],lru=res['lru'],pairs=res['pairs'],
                           linked=res['linked'],held=res['held'],first=res['first']))
    return dict(question=q,checks=checks)


def tick(state):
    book=state.setdefault('pairs',dict(total=0,skipped=0,history=[],hits=[0,0,0],held=[0,0]))
    row=state['transfer']['history'][-1]
    if book.get('pending'):
        book['last']=follow(book['pending'])
        book['followed']=book.get('followed',0)+1
    result=experiment(row)
    book['pending']=propose(row,result)
    book['ready']=result is not None
    if not result:
        book['skipped']+=1
        return
    result['run']=state['evolution']['run']
    book['total']+=1
    book['history']=(book['history']+[result])[-8:]
    for i,k in enumerate(('original','same','changed')):
        book['hits'][i]+=int(bool(result[k]['linked']))
        if i: book['held'][i-1]+=int(bool((result[k]['held'] or {}).get('linked')))


def summary(book):
    extra=[]
    if book.get('last'):
        last=book['last']
        extra.append(f"직전 질문 {last['question']['n']}번 · 보관 칸만 변경한 후속 시험 누계 {book['followed']}회")
        for check in last['checks']:
            fixed='재현' if (check['held'] or {}).get('linked') else '미재현'
            if not last['question']['positions']: fixed='대상 없음'
            extra.append(f"- {check['capacity']}칸 · 규칙 {check['reads']}회 / LRU {check['lru']}회 · 새로 찾은 쌍 {check['linked']}개 · 원래 위치 {fixed}")
    if book.get('pending'):
        q=book['pending']
        a=book['history'][-1][q['source']]
        gain=(a['first'] or {}).get('gain',0)
        extra.append(f"다음 질문 {q['n']}번 ({q['source']}) · 규칙 {a['reads']}회 / LRU {a['lru']}회")
        if q['positions']: extra.append(f"첫 쌍으로 {a['reads']-gain}회. {q['capacities']}칸에서도 같은 두 위치가 통할까?")
        else: extra.append(f"이번에 쌍을 찾지 못했다. {q['capacities']}칸에서 다시 찾으면 나타날까?")
    return ['## Q16 · 두 결정을 함께 바꿨을 때만 생기는 이득','',
            *extra,'',
            f"손실 사례 {book['total']}개 · 고정 비용 제외 후 보류 {book['skipped']}개",
            '쌍을 다시 찾은 사례 수 (원본, 새 입력, 생성 설정 변경) '+str(book['hits']),
            '원래 두 위치로도 확인한 사례 수 (새 입력, 생성 설정 변경) '+str(book['held']),
            '[가설과 독립 검산](https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/080)','']
