"""Lossless integer series experiments. A file holds one canonical sequence of integers."""
import argparse
import json
import struct
import zlib
from pathlib import Path

MAX_ITEMS = 200000
MAX_ABS = 2**45
MAGIC = b'DLS1'
MAX_BYTES = 8*MAX_ITEMS+128
MAX_DEPTH = 6
MAX_LAG = 255
LEARNED = None  # frozen by export


def checked(xs):
    if not isinstance(xs,list) or not 1<=len(xs)<=MAX_ITEMS:
        raise ValueError('expected 1..200000 integers')
    if any(type(v)!=int or abs(v)>MAX_ABS for v in xs):
        raise ValueError('integer outside supported range')
    return xs


def recipe_ok(lags):
    if len(lags)>MAX_DEPTH or any(type(i)!=int or not 1<=i<=MAX_LAG for i in lags):
        raise ValueError('invalid predictor')
    return tuple(lags)


def residual(xs,lags):
    values = xs
    for k in recipe_ok(lags):
        values = values[:k]+[x-y for x,y in zip(values[k:],values)]
    return values


def encode(xs,lags):
    checked(xs)
    ops = recipe_ok(lags)
    raw = struct.pack('<%dq'%len(xs),*residual(xs,ops))
    head = MAGIC+struct.pack('<IB',len(xs),len(ops))+bytes(ops)
    return head+struct.pack('<I',zlib.crc32(head))+zlib.compress(raw,9)


def decimal(xs):
    checked(xs)
    return b'DLT1'+zlib.compress(','.join(map(str,xs)).encode('ascii'),9)


def decode(blob):
    if blob[:4]==b'DLT1' and len(blob)<=MAX_BYTES:
        reader = zlib.decompressobj()
        text = reader.decompress(blob[4:],MAX_ITEMS*18+1)
        if (not reader.eof or reader.unused_data or reader.unconsumed_tail or
                len(text)>MAX_ITEMS*18 or text.count(b',')>=MAX_ITEMS):
            raise ValueError('invalid text payload')
        return checked([int(x) for x in text.split(b',')])
    if len(blob)<10 or len(blob)>MAX_BYTES or blob[:4]!=MAGIC:
        raise ValueError('invalid DLS1 stream')
    n,d = struct.unpack_from('<IB',blob,4)
    if not 1<=n<=MAX_ITEMS or d>MAX_DEPTH or len(blob)<=13+d:
        raise ValueError('invalid length')
    if struct.unpack_from('<I',blob,9+d)[0]!=zlib.crc32(blob[:9+d]):
        raise ValueError('damaged header')
    ops = recipe_ok(blob[9:9+d])
    reader = zlib.decompressobj()
    data = reader.decompress(blob[13+d:],8*n+1)
    if not reader.eof or reader.unused_data or reader.unconsumed_tail or len(data)!=8*n:
        raise ValueError('incomplete or excessive payload')
    out = list(struct.unpack('<%dq'%n,data))
    for k in reversed(ops):
        for j in range(k,n): out[j]+=out[j-k]
    return checked(out)


def choose(xs,lags):
    # An application sees all values when packing. Always retain cheaper fallbacks.
    controls = [encode(xs,()),encode(xs,(1,)),encode(xs,(1,1)),decimal(xs)]
    candidate = encode(xs,lags)
    # A common lag may be an integer multiple of the useful local period.
    divisors = sorted({k for lag in lags for k in range(2,lag) if lag%k==0})
    simpler = [encode(xs,[k]) for k in divisors]
    best = min(controls+simpler+[candidate],key=len)
    for blob in controls+simpler+[candidate]:
        if decode(blob)!=xs: raise ValueError('round trip')
    return best,dict(n=len(xs),controls=list(map(len,controls)),trial=len(candidate),
                     simpler=[[k,len(b)] for k,b in zip(divisors,simpler)],
                     chosen='decimal' if best[:4]==b'DLT1' else list(best[9:9+best[8]]),
                     stored=len(best),family_saved=min(map(len,controls))-len(best),
                     saved=min(map(len,controls+simpler))-len(candidate))


def discover(values,memories=()):
    """Use repeated residual values to propose new lags. Keep full descriptions in scores."""
    checked(values)
    if len(values)<64: raise ValueError('need at least 64 training values')
    tried={}
    def grade(lags):
        key = tuple(sorted(lags))
        if key not in tried:
            blob = encode(values,key)
            if decode(blob)!=values: raise ValueError('round trip')
            tried[key] = len(blob)
        return tried[key],len(key),key
    beam=[(),(1,),(1,1)]
    for op in memories:
        key = tuple(sorted(recipe_ok(op)))
        if key and max(key)<len(values): beam.append(key)
    for _ in range(3):
        pool = set(beam)
        for parent in beam:
            if len(parent)==MAX_DEPTH: continue
            errors = residual(values,parent)
            # Repeated gaps and large mistakes give different suggestions.
            gaps,prev = {},{}
            for j,v in enumerate(errors):
                if v in prev:
                    gap = j-prev[v]
                    if gap<=MAX_LAG: gaps[gap]=gaps.get(gap,0)+1
                prev[v]=j
            common = sorted(gaps,key=lambda k:(-gaps[k],k))[:3]
            extreme = sorted(range(len(errors)),key=lambda j:-abs(errors[j]))[:24]
            limit = min(MAX_LAG,len(values)//3)
            def loss(k):
                return sum(abs(errors[j]-(errors[j-k] if j>=k else 0)) for j in extreme)
            repairs = sorted(range(1,limit+1),key=lambda k:(loss(k),k))[:3]
            for k in set(common+repairs+[1]):
                pool.add(tuple(sorted(parent+(k,))))
        beam = sorted(pool,key=grade)[:3]
    return list(beam[0]),[dict(lags=list(k),size=v) for k,v in sorted(tried.items())]


def export(lags,path):
    if LEARNED is not None: raise ValueError('this is a fixed tool')
    source = Path(__file__).read_text(encoding='utf8')
    marker = 'LEARNED = None  # frozen by export'
    path.write_text(source.replace(marker,'LEARNED = '+repr(list(recipe_ok(lags))),1),encoding='utf8')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('operation',choices=('learn','pack','unpack'))
    cli.add_argument('source',type=Path)
    cli.add_argument('destination',type=Path)
    args = cli.parse_args()
    if args.destination.exists(): raise ValueError('choose a new destination')
    if args.source.stat().st_size>8_000_000: raise ValueError('input too large')
    if args.operation=='unpack':
        values = decode(args.source.read_bytes())
        args.destination.write_text(json.dumps(values),encoding='utf8')
        print('restored',len(values))
        return
    values = checked(json.loads(args.source.read_text(encoding='utf-8-sig')))
    if args.operation=='learn':
        rule,history = discover(values[:8192])
        export(rule,args.destination)
        print(json.dumps(dict(lags=rule,tried=len(history))))
        return
    rule = LEARNED if LEARNED is not None else []
    blob,stats = choose(values,rule)
    args.destination.write_bytes(blob)
    print(json.dumps(stats))


if __name__=='__main__': main()
