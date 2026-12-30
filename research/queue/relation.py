"""Discover exact, sparse integer relations without a predefined output column."""
import argparse
import csv
from fractions import Fraction
from itertools import combinations, islice
import json
from pathlib import Path
import random

FIXED = None  # relation snapshot
LIMIT = 4096


def load(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.reader(f)
        fields = next(reader,[])
        rows = list(islice(reader,LIMIT))
    if len(fields)>64 or len(set(fields))!=len(fields) or any(len(r)!=len(fields) for r in rows):
        return {}
    data = {}
    for key,values in zip(fields,zip(*rows)):
        try:
            v = [int(x) for x in values]
        except ValueError:
            continue
        if max(map(abs,v))<=10**10 and len(key)<=80:
            data[key]=v
    return data


def solve(matrix):
    """Exact elimination. Stop as soon as the available design has full rank."""
    n = len(matrix[0])-1
    basis = {}
    for row in matrix:
        v = list(map(Fraction,row))
        for j in sorted(basis):
            if v[j]:
                v = [a-v[j]*b for a,b in zip(v,basis[j])]
        lead = next((i for i,x in enumerate(v[:-1]) if x),None)
        if lead is None:
            if v[-1]: return None
            continue
        v = [a/v[lead] for a in v]
        for j,b in basis.items():
            if b[lead]:
                basis[j] = [a-b[lead]*x for a,x in zip(b,v)]
        basis[lead] = v
        if len(basis)==n:
            out = [basis[i][-1] for i in range(n)]
            if any(x.denominator!=1 or abs(x)>100000 for x in out): return None
            return list(map(int,out))
    return None


def values(data,term):
    x = data[term[0]]
    if len(term)==1: return x
    y = data[term[1]]
    return [a*b for a,b in zip(x,y)]


def predict(model,row):
    total = model['bias']
    for coefficient,term in model['terms']:
        v = coefficient
        for name in term:
            x = row[name]
            if type(x)!=int or abs(x)>10**10: raise ValueError('integer input required')
            v *= x
        total += v
    return total


def gap(row,pair):
    return row[pair[0]]-(row[pair[1]] if len(pair)>1 else 0)


def admitted(model,row):
    return all(gap(row,axis)>=bound for axis,bound in model.get('guard',[]))


def boundary(model,cases):
    """Greedy cover of observed errors by simple inequalities, preserving all matches."""
    names = sorted({x for _,term in model['terms'] for x in term})
    axes = [[x] for x in names]+[[a,b] for a in names for b in names if a!=b]
    good,bad = [],[]
    for row,actual in cases:
        (good if predict(model,row)==actual else bad).append(row)
    if not good: raise ValueError('no confirming examples')
    thresholds = [(axis,min(gap(row,axis) for row in good)) for axis in axes]
    guard = []
    while bad and len(guard)<6:
        axis,low = max(thresholds,key=lambda item:sum(gap(row,item[0])<item[1] for row in bad))
        remaining = [row for row in bad if gap(row,axis)>=low]
        if len(remaining)==len(bad): break
        guard.append([axis,low])
        bad=remaining
    return dict(model,guard=guard),len(bad)


def describe(model):
    text = str(model['bias'])
    for c,term in model['terms']:
        text += (' + ' if c>0 else ' − ')+('' if abs(c)==1 else str(abs(c))+'×')+'×'.join(term)
    return model['target']+' = '+text


def fit(data,inputs,target):
    terms = [[key] for key in inputs]+[list(t) for t in combinations(inputs,2)]
    features = [values(data,t) for t in terms]
    y = data[target]
    probe = sorted({i*(len(y)-1)//15 for i in range(16)})
    tries = 0
    for degree in range(1,4):
        for idx in combinations(range(len(terms)),degree):
            tries+=1
            coef = solve([[1]+[features[j][i] for j in idx]+[y[i]] for i in probe])
            if coef is None or 0 in coef[1:]: continue
            if degree==1 and len(terms[idx[0]])==1 and coef==[0,1]: continue
            if any(coef[0]+sum(c*features[j][i] for c,j in zip(coef[1:],idx))!=v
                   for i,v in enumerate(y)):
                continue
            return dict(target=target,bias=coef[0],
                        terms=[[c,terms[j]] for c,j in zip(coef[1:],idx)]),tries
    return None,tries


def discover(data,seed=87):
    if not data: return []
    n = len(next(iter(data.values())))
    if n<36: return []
    cut = 2*n//3
    train = {k:v[:cut] for k,v in data.items() if len(set(v[:cut]))>=3}
    rng = random.Random(seed)
    results = []
    for j,target in enumerate(train):
        earlier = list(train)[:j]
        if not earlier: continue
        inputs = earlier if len(earlier)<=4 else rng.sample(earlier,4)
        model,tried = fit(train,inputs,target)
        result = dict(target=target,inputs=inputs,tried=tried,model=model,train=cut,test=n-cut)
        if model:
            misses = []
            for i in range(cut,n):
                row = {key:data[key][i] for key in inputs}
                guess = predict(model,row)
                if guess!=data[target][i]:
                    misses.append(dict(row=i,inputs=row,guess=guess,actual=data[target][i]))
            result.update(errors=len(misses),first=misses[0] if misses else None,
                          formula=describe(model))
        results.append(result)
    return results


def export(model,path):
    if FIXED is not None: raise ValueError('already fixed')
    source = Path(__file__).read_text(encoding='utf8')
    path.write_text(source.replace('FIXED = None  # relation snapshot','FIXED = '+repr(model),1),
                    encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--export',type=Path)
    parser.add_argument('--target')
    parser.add_argument('--seed',type=int,default=87)
    args = parser.parse_args()
    if FIXED is not None:
        row = json.loads(args.input.read_text(encoding='utf-8-sig'))
        value = predict(FIXED,row)
        ok = admitted(FIXED,row)
        print(json.dumps(dict(hypothesis=describe(FIXED),estimate=value if ok else None,
                              guard=FIXED.get('guard',[]),admitted=ok),ensure_ascii=False))
        return
    reports = discover(load(args.input),args.seed)
    print(json.dumps(reports,ensure_ascii=False))
    if args.export:
        if args.export.exists(): raise ValueError('choose a new file')
        selected = next((r for r in reports if r['target']==args.target and r.get('errors')==0),None)
        if not selected: raise ValueError('no independently checked relation for this column')
        export(selected['model'],args.export)


if __name__=='__main__': main()
