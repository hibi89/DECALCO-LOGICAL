"""Composed search policies for lossless integer transforms. No dynamic execution."""
import random
import json
from pathlib import Path
import sequence

POLICY = None  # fixed strategy
WIDTH = 8
FIXED_LAGS = [2,3,4,5,6,7,8,16]
OBSERVE = ('raw','diff','best')
SIGNAL = ('equal','extreme','sample','near','changes')
APPLY = ('single','append','double','slope','factor')


def valid(policy):
    return (len(policy)==WIDTH and all(len(i)==3 and i[0] in OBSERVE and
            i[1] in SIGNAL and i[2] in APPLY for i in policy))


def ranked(values,signal):
    cap = min(255,len(values)//3)
    if signal=='equal':
        prev,gaps = {},{}
        for i,v in enumerate(values):
            if v in prev:
                k=i-prev[v]
                if k<=cap: gaps[k]=gaps.get(k,0)+1
            prev[v]=i
        return sorted(range(1,cap+1),key=lambda k:(-gaps.get(k,0),k))
    if signal=='extreme':
        positions=sorted(range(len(values)),key=lambda i:-abs(values[i]))[:24]
        return sorted(range(1,cap+1),key=lambda k:sum(
            abs(values[j]-(values[j-k] if j>=k else 0)) for j in positions))
    if signal=='changes':
        positions=[j for j in range(1,len(values)) if values[j]!=values[j-1]]
        if len(positions)>64: positions=[positions[i*len(positions)//64] for i in range(64)]
    else:
        positions=[cap+i*(len(values)-cap)//64 for i in range(64)]
    def cost(k):
        differences=[abs(values[j]-(values[j-k] if j>=k else 0)) for j in positions]
        if signal=='near': return sum(x!=0 for x in differences)
        return sum(x.bit_length() for x in differences)
    return sorted(range(1,cap+1),key=cost)


class Column:
    def __init__(self,values):
        self.values=sequence.checked(values)
        if len(values)<64: raise ValueError('at least 64 integers required')
        self.sizes={}
        self.orders={}
        self.features={}
        self.basic=[(),(1,),(1,1),None]
        self.base=min(self.size(k) for k in self.basic)

    def blob(self,k):
        return sequence.decimal(self.values) if k is None else sequence.encode(self.values,k)

    def size(self,k):
        if k not in self.sizes:
            blob=self.blob(k)
            if sequence.decode(blob)!=self.values: raise ValueError('decode mismatch')
            self.sizes[k]=len(blob)
        return self.sizes[k]

    def order(self,k,signal):
        key=(k,signal)
        if key not in self.orders:
            if k not in self.features:
                self.features[k]=sequence.residual(self.values,k)
            self.orders[key]=ranked(self.features[k],signal)
        return self.orders[key]

    def search(self,method,seed=74033):
        used=self.basic[:]
        if method=='fixed':
            extra=FIXED_LAGS
        elif method=='random':
            extra=random.Random(seed).sample(range(2,min(255,len(self.values)//3)+1),WIDTH)
        elif method=='q7':
            extra=[]
            for pair in zip(self.order((),'equal'),self.order((),'extreme')):
                extra.extend(k for k in pair if k!=1 and k not in extra)
                if len(extra)>=WIDTH: break
        else:
            if not valid(method): raise ValueError('bad strategy')
            extra=None
        for i in range(WIDTH):
            if extra is not None:
                trial=(extra[i],)
            else:
                observe,signal,action=method[i]
                best=min((k for k in used if k is not None),key=self.size)
                origin={'raw':(),'diff':(1,),'best':best}[observe]
                trial=None
                for k in self.order(origin,signal):
                    if action=='single': key=(k,)
                    elif action=='append': key=tuple(sorted(best+(k,)))
                    elif action=='double': key=(k,k)
                    elif action=='slope': key=(1,k)
                    else:
                        factor=next((v for v in range(2,k) if k%v==0 and (k//v,) not in used),1)
                        key=(k//factor,)
                    if len(key)<=6 and key not in used:
                        trial=key
                        break
                if trial is None: trial=next((k,) for k in range(2,20) if (k,) not in used)
            if trial in used: raise ValueError('duplicate candidate')
            used.append(trial)
            self.size(trial)
        winner=min(used,key=self.size)
        return dict(size=self.size(winner),winner=winner,tried=used,
                    sizes=[self.size(k) for k in used])


def export(policy,path):
    if not valid(policy) or POLICY is not None or path.exists(): raise ValueError('export refused')
    codec=Path(sequence.__file__).read_text(encoding='utf8').split('def discover(')[0]
    src=Path(__file__).read_text(encoding='utf8')
    src=src.replace('\nimport sequence\n','\n'+codec+'\n',1)
    src=src.replace('sequence.checked(','checked(').replace('sequence.encode(','encode(')
    src=src.replace('sequence.decimal(','decimal(').replace('sequence.decode(','decode(')
    src=src.replace('sequence.residual(','residual(')
    src=src.replace('POLICY = None  # fixed strategy','POLICY = '+repr(policy),1)
    path.write_text(src,encoding='utf8')


def main():
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('operation',choices=['pack','unpack'])
    cli.add_argument('source',type=Path)
    cli.add_argument('dest',type=Path)
    args=cli.parse_args()
    if args.dest.exists() or args.source.stat().st_size>8_000_000: raise ValueError('file limits')
    if args.operation=='unpack':
        xs=sequence.decode(args.source.read_bytes())
        args.dest.write_text(json.dumps(xs),encoding='utf8')
        print(len(xs))
        return
    c=Column(json.loads(args.source.read_text(encoding='utf-8-sig')))
    report=c.search(POLICY or 'q7')
    args.dest.write_bytes(c.blob(report['winner']))
    print(json.dumps(report))


if __name__=='__main__': main()
