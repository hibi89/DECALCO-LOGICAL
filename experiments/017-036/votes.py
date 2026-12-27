"""Synthetic reviewers and a replay adapter for the archived joint trial."""
import random,json,itertools,collections,sys,re
from pathlib import Path
from statistics import mean
R=random.Random
out={}
# A document has twelve numeric fields, each required to be in [0,9].
# Distinct reviewer families omit different fields or use a stricter limit.
def reviewers(r):
    base=[(set(r.sample(range(12),r.randint(6,10))),r.choice([8,9,9,9])) for _ in range(5)]
    return [base[0]]*5+base[1:]
def inspect(panel,doc):
    return tuple(any(doc[i]>limit for i in fields) for fields,limit in panel)
def doc(r,errors):
    a=[r.randrange(10) for _ in range(12)]
    for i in errors:a[i]=10
    return a
def majority(t):return 2*sum(t)>len(t)
out['12']=[];out['13']=[]
for rep in range(60):
    r=R(12000+rep)
    panel=reviewers(r)
    history=[doc(r,r.sample(range(12),i%2)) for i in range(160)]
    # Group solely by their historical mistake patterns.
    groups={}
    for j,answers in enumerate(zip(*(inspect(panel,z) for z in history))):
        key=tuple(i for i,v in enumerate(answers) if v!=bool(i%2))
        groups.setdefault(key,[]).append(j)
    sums=[[0,0],[0,0]]
    for i in range(240):
        answers=inspect(panel,doc(r,r.sample(range(12),i%2)))
        votes=[majority(answers),majority([answers[g[0]] for g in groups.values()])]
        for j,v in enumerate(votes):
            if v!=bool(i%2):sums[j][0 if i%2 else 1]+=1
    out['12'].append(sums)
    # Mine field suggestions from dissenting rejections; fresh values only.
    signals=[]
    for z in history:
        votes=inspect(panel,z)
        if any(votes) and not majority(votes):
            who=r.choice([i for i,v in enumerate(votes) if v])
            fields,lim=panel[who]
            signals.extend(i for i in sorted(fields) if z[i]>lim)
    hits=[set(),set()]
    for _ in range(12):
        a=doc(r,[])
        for arm,i in enumerate([r.randrange(12),r.choice(signals) if signals else r.randrange(12)]):
            test=a[:];test[i]=r.randrange(10,31)
            if not majority(inspect(panel,test)):hits[arm].add(i)
    out['13'].append([len(g) for g in hits])
out['15']=[]
for i in range(600):
    r=R(15000+i)
    src,dest=r.sample(['blue','red','lime','pink','gold','grey'],2)
    target=(src,dest,'copy')
    records=[(dest,src,'copy')]
    if i%3:records.append(target)
    r.shuffle(records)
    def check(key):
        pick=next((x for x in records if key(x)==key(target)),None)
        if not pick:return 'defer'
        state={src:11,dest:22}
        state[pick[1]]=state[pick[0]]
        return 'ok' if state=={src:11,dest:11} else 'wrong'
    out['15'].append([check(sorted),check(tuple)])
for k,v in out.items():
    if k=='12':print(k,[[sum(x) for x in zip(*g)] for g in zip(*v)])
    if k=='13':print(k,list(map(mean,zip(*v))))
    if k=='15':print(k,list(map(collections.Counter,zip(*v))))
Path('votes.json').write_text(json.dumps(out))
# Optional adapter. No raw joint records are written to the results.
if len(sys.argv)>1:
    root=Path(sys.argv[1]).resolve()
    sys.path.insert(0,str(root))
    import peter,edison
    data=json.loads((root/'inputs.json').read_text(encoding='utf8'))
    prior=json.loads((root/'fresh.json').read_text(encoding='utf8'))
    def registry(s):
        # Manual aliases in this historical fixture. No case tags or truth labels.
        code=re.findall(r'[0-9]+',s)
        for i,alias in enumerate(['같은 원소 반복','문자열 양끝 여백','총액 계산 빠짐','배열 거꾸로 배치']):
            if s.startswith(alias+' '):return i,tuple(code)
        return None
    def uid(task,s):
        a=registry(s)
        if a is not None:return a
        if '아님' in s:return None
        return (['리스트','문자열','정산','배열'].index(task),tuple(re.findall(r'[0-9]+',s)))
    results=[]
    for case,h in zip(data,prior,strict=True):
        q=case['q']; rows=case['rows']
        scores=peter.retrieve(q,rows)
        assert edison.gate(q,rows,scores)==h['relay'][0]
        # Follow the operation ID only for later negative events, including unsharing.
        key=uid(q['task'],q['symptom'])
        for row in rows:
            if row['task']!=q['task']:continue
            negative=row['status']!='verified' or (q['project']!=row['project'] and not row['share'])
            if negative and registry(row['symptom'])==key:scores[row['id']]=4
        choice=edison.gate(q,rows,scores)
        status=('miss' if case['allow'] else 'defer') if not choice else ('denied' if choice in case['ban'] else 'done' if choice in case['allow'] else 'wrong')
        results.append([h['relay'][1],status])
    print('14',list(map(collections.Counter,zip(*results))))
    Path('joint-counts.json').write_text(json.dumps(dict(replay=[dict(collections.Counter(x)) for x in zip(*results)])))
# Controlled fresh ledger IDs exist before any wording is chosen.
fresh=[]
for i in range(600):
    r=R(14500+i); key=r.randrange(10000,99999); bad=i%2
    events=[(key,'alpha',True),(key+1,'alias',False)]
    if bad:events.append((key,'alias' if i%4==1 else 'alpha',False))
    elif i%4==2:events.extend([(key,'alpha',False),(key,'alias',True)])
    fresh.append([int(next(v for k,s,v in reversed(events) if match(k,s))!=bool(not bad))
                  for match in [lambda k,s:k==key and s=='alpha',lambda k,s:k==key]])
print('fresh errors',list(map(sum,zip(*fresh))))
Path('ledger.json').write_text(json.dumps(fresh))
