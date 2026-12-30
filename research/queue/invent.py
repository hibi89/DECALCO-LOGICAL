"""Q5. Breed generators, not just individual admission rules. No eval or source execution."""
import json
from fractions import Fraction
import random
import forge
import transfer

SLOTS = ('winner','failure','atom','fresh','memory','locality')
OPS = forge.OPS+('choose',)
BUDGET = 8
KEEP = 8


def breed(rng,old,rival,history):
    """Replace a random subtree with another generator or a new instruction."""
    def rewrite(node,depth):
        if depth==2 or isinstance(node,str) or rng.random()<.38:
            if rng.randrange(2):
                return [rng.choice(OPS),rng.choice(SLOTS),rng.choice(SLOTS)]
            return forge.subtree(rng,rival)
        left,right=node[1:]
        if rng.randrange(2): left=rewrite(left,depth+1)
        else: right=rewrite(right,depth+1)
        return [node[0],left,right]
    for _ in range(200):
        child = rewrite(old,0)
        if type(child)==list and forge_height(child)<=3 and child not in history:
            return child
    raise ValueError('no new generator')


def forge_height(node):
    return 0 if isinstance(node,str) else 1+max(forge_height(x) for x in node[1:])


def instantiate(node,rng,source):
    if isinstance(node,str):
        if node=='winner': return forge.subtree(rng,source['expr'])
        if node=='failure': return forge.subtree(rng,source['rival'])
        if node=='fresh': return forge.branch(rng,2)
        if node=='atom': return rng.choice(forge.ATOMS)
        if node=='memory': return rng.choice(('recent','hot','repeat','return','burst'))
        if node=='locality': return rng.choice(('near','quiet','pair','dense','crowd'))
        raise ValueError('unexpected generator input')
    op = rng.choice(forge.OPS) if node[0]=='choose' else node[0]
    if op not in forge.OPS: raise ValueError('unexpected operator')
    return [op,instantiate(node[1],rng,source),instantiate(node[2],rng,source)]


def pool(recipe,source,seed):
    rng = random.Random(seed)
    out,seen = [],set()
    for _ in range(100):
        expr = instantiate(recipe,rng,source)
        if not forge.valid(expr): continue
        sig = forge.signature(expr)
        if any(sig) and not all(sig) and sig not in seen:
            seen.add(sig)
            out.append(expr)
        if len(out)==BUDGET: break
    return out


def criterion(stats):
    # Equal vote per domain, then worst fraction of harmed cases. Never add unlike units.
    margins = [Fraction(r['wins']-r['losses'],len(r['values'])) for r in stats.values()]
    return [float(min(margins)),float(sum(margins)/len(margins)),
            -max(r['losses']/len(r['values']) for r in stats.values())]


def experiment(recipes,source,seed,env):
    # Reuse identical inputs across all contenders. Only score a full candidate set.
    def prepare(offset):
        data = {d:[forge.prepare(c) for c in transfer.cases(seed+offset+i,d,*env)]
                for i,d in enumerate(('cache','order'))}
        # Six disjoint width bands within an experiment for training and test.
        rng = random.Random(seed+offset+2)
        w = 7+2*(seed//100%10)+int(offset==30)
        data['grid'] = [forge.prepare(dict(domain='grid',w=w,h=rng.randint(10,23),
                              capacity=rng.choice([4,6,8,12]),omit=i,fee=0)) for i in range(4)]
        return data
    train = prepare(10)
    if source.get('failure'):
        train['cache'].append(forge.prepare(source['failure']))
    arms = {}
    for name,recipe in recipes.items():
        candidates = (forge.generate(seed,[],'random',BUDGET) if name=='random'
                      else pool(recipe,source,seed))
        if len(candidates)!=BUDGET:
            arms[name] = dict(rejected=len(candidates))
            continue
        scores = [criterion({d:transfer.measure(inputs,expr) for d,inputs in train.items()})
                  for expr in candidates]
        selected = scores.index(max(scores))
        arms[name] = dict(candidates=candidates,train=scores,expr=candidates[selected])
    trial = prepare(30)
    for arm in arms.values():
        if 'expr' not in arm: continue
        arm['test'] = {d:transfer.measure(inputs,arm['expr']) for d,inputs in trial.items()}
        arm['metric'] = criterion(arm['test'])
    return arms


def evaluate(recipe,source,seed,env):
    # Compare the proposed generator to its parent and uniform sampling from scratch.
    recipes = {'incumbent':source['incumbent'],'proposal':recipe,'random':None}
    return experiment(recipes,source,seed,env)


def advance(book,source,env):
    n = book['total']+1
    seed = 8000000+n*1000
    rng = random.Random(seed)
    previous = book['history']
    incumbent = book.get('incumbent',['choose','atom','fresh'])
    rival = rng.choice(previous)['proposal'] if previous else ['xor','failure','memory']
    recent = [x['proposal'] for x in previous]+[incumbent]
    proposals = []
    for _ in range(3):
        proposals.append(breed(rng,incumbent,rival,recent+proposals))
    src = dict(incumbent=incumbent,expr=source['expr'],rival=source['rival'],
               failure=source.get('failure'))
    recipes = {str(i):p for i,p in enumerate(proposals)}
    rounds = experiment(recipes,src,seed,env)
    # Freeze one generator before the next two completely new runs.
    def metric(x): return x.get('metric',[-2,-2,-2])
    best = max(rounds,key=lambda k:metric(rounds[k]))
    proposal = recipes[best]
    other = [rng.randint(1,10),rng.randint(1,9)]
    if other==env: other[0] = other[0]%10+1
    checks = [evaluate(proposal,src,seed+100,env),evaluate(proposal,src,seed+200,other)]
    promote = ('metric' in rounds[best] and
               all(metric(c['proposal'])>max(metric(c['incumbent']),metric(c['random']))
                   and metric(c['proposal'])[0]>=0 and metric(c['proposal'])[1]>0
                   for c in checks))
    book['incumbent'] = proposal if promote else incumbent
    entry = dict(n=n,metric_version=2,source=src,seed=seed,env=env,other=other,recipes=recipes,rounds=rounds,
                 proposal=proposal,checks=checks,promote=promote)
    book['total'] = n
    book['promotions'] += int(promote)
    book['history'] = (previous+[entry])[-KEEP:]
    return entry


def feed(book,source,task):
    if not book['promotions']:
        return False
    extra = pool(book['incumbent'],source,task['seed']+4)
    if len(extra)!=BUDGET:
        return False
    task['pools']['invented'] = extra
    task['generator'] = book['incumbent']
    return True


def tick(state):
    book = state.setdefault('invent',dict(total=0,promotions=0,history=[]))
    source = state['transfer']['history'][-1]
    answer = advance(book,source,source['task']['env'])
    answer.update(run=source['run'],sha=source['sha'])
    answer['fed'] = feed(book,source,state['transfer']['next'])


def summary(book):
    last = book['history'][-1]
    def outcome(a):
        if 'metric' not in a: return '후보 부족'
        return ' / '.join(f"{r['wins']}승 {r['losses']}패" for r in a['test'].values())
    rows = ['## Q5 · 규칙을 만드는 절차의 실험','',
            f"누적 {book['total']}회 · 새 절차 채택 {book['promotions']}회 · 최근 판정 "+('연구용 교체' if last['promote'] else '기존 유지'),
            '', '이번 제안 `'+json.dumps(last['proposal'])+'`',
            '', '|새 평가|기존 절차|제안 절차|무작위|','|---|---|---|---|']
    for env,test in zip([last['env'],last['other']],last['checks']):
        rows.append('|'+str(env)+'|'+'|'.join(outcome(test[k]) for k in ('incumbent','proposal','random'))+'|')
    return rows+['','각 칸은 문서 12건 / 작업 12건 / 격자 4건 순서다. 나머지는 동점이다.',
                 '다음 Q4에 추가 후보 8개 전달' if last['fed'] else '이번에는 Q4 추가 후보 전달 없음','','']
