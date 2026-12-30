"""087. Reproduce the frozen transfer cases and check all tiny forward DAGs."""
from itertools import combinations,product
import json
from pathlib import Path
import sys
import forge
import order_witness as w

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'experiments/087'


def exhaustive():
    counts=dict(inputs=0,plans=0,forks=0,added=0)
    for n in range(1,5):
        pairs=list(combinations(range(n),2))
        for mask in range(1<<len(pairs)):
            deps=[list(pair) for i,pair in enumerate(pairs) if mask>>i&1]
            for items in product(range(3),repeat=n):
                for c in range(1,5):
                    case=dict(domain='order',capacity=c,items=list(items),deps=deps,fee=0)
                    counts['inputs']+=1
                    schedules={}
                    for p in (None,*forge.ATOMS):
                        plan=w.run(case,p)
                        counts['plans']+=1
                        schedules.setdefault(tuple(plan[1]),(p,plan))
                    for (p,x),(q,y) in combinations(schedules.values(),2):
                        witness=w.isolate(case,p,q,[x,y])
                        assert witness and abs(witness['costs'][0]-witness['costs'][1])==1
                        counts['forks']+=1
                        counts['added']+=int(witness['added'])
    return counts


def main():
    bank=json.loads((OUT.parent/'085/results.json').read_bytes())['rows']
    rows=[]
    for row in bank:
        proof=row['proof']
        if not proof['guess']: continue
        seed=87000000+1000*row['block']+row['t']
        result=w.experiment(proof['original'],proof['guess'],seed)
        t=result['totals']
        assert t['raw']<=t['fork']==t['trimmed']+t['extra']==t['final']
        rows.append(result)
    assert len(rows)==25
    totals={k:sum(x['totals'][k] for x in rows) for k in rows[0]['totals']}
    print(totals,flush=True)
    tiny=exhaustive()
    print(tiny,flush=True)
    result=dict(totals=totals,tiny=tiny,rows=rows)
    path=OUT/'results.json'
    if '--freeze' in sys.argv:
        with path.open('x',encoding='utf8') as f: json.dump(result,f,indent=1)
    assert json.loads(path.read_bytes())==result


if __name__=='__main__': main()
