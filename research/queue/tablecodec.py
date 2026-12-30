"""DLC1 experimental lossless compressor for simple comma-separated tables."""
import argparse
import json
from pathlib import Path
import struct
import zlib

MAX = 3_000_000
MAGIC = b'DLC1'
MODELS = []  # generated relation list


def limit(raw):
    if len(raw)>MAX: raise ValueError('table larger than 3 MB')
    return raw


def columns(raw):
    if b'"' in raw or b'\x00' in raw: raise ValueError('literal mode')
    eol = b'\r\n' if b'\r\n' in raw else b'\n'
    end = raw.endswith(eol)
    lines = raw.split(eol)
    if end: lines.pop()
    if not 2<=len(lines)<=60001: raise ValueError('row count')
    header = lines[0].split(b',')
    if not 1<=len(header)<=64 or len(header)!=len(set(header)) or len(lines)*len(header)>600000:
        raise ValueError('column count')
    if any(line.count(b',')+1!=len(header) or b'\r' in line or b'\n' in line for line in lines):
        raise ValueError('not rectangular')
    return eol,end,header,list(zip(*(line.split(b',') for line in lines[1:])))


def spec(model,header):
    # Store only column positions, arithmetic coefficients and target location.
    names = [x.decode('utf8') for x in header]
    return [names.index(model['target']),model['bias'],
            [[a,[names.index(x) for x in term]] for a,term in model['terms']]]


def prediction(rule,cols,n):
    dest,bias,terms = rule
    if (type(dest)!=int or not 0<=dest<len(cols) or type(bias)!=int or abs(bias)>100000
            or not isinstance(terms,list) or not 1<=len(terms)<=3):
        raise ValueError('invalid expression')
    values=[bias]*n
    for coeff,idx in terms:
        if (type(coeff)!=int or abs(coeff)>100000 or not 1<=len(idx)<=2
                or any(type(i)!=int or not 0<=i<dest for i in idx)):
            raise ValueError('forward reference')
        for j in range(n):
            v=coeff
            for i in idx:
                cell = cols[i][j]
                if not 1<=len(cell)<=12: raise ValueError('input width')
                v *= int(cell)
            values[j]+=v
    return [str(v).encode('ascii') for v in values]


def transpose(raw,rules):
    sep,end,header,cols=columns(raw)
    n=len(cols[0])
    rules=sorted(rules,key=lambda r:r[0])
    for rule in reversed(rules):
        # Empty token means exact. Every exception stays verbatim.
        estimate=prediction(rule,cols,n)
        cols[rule[0]]=[b'' if x==v else b'!'+x for x,v in zip(cols[rule[0]],estimate)]
    metadata=json.dumps([len(sep),int(end),n,rules],separators=(',',':')).encode('ascii')
    return metadata+b'\n'+b','.join(header)+b'\n'+b'\n'.join(b','.join(c) for c in cols)


def restore(data):
    meta,names,body=data.split(b'\n',2)
    if len(meta)>8192 or names.count(b',')>63: raise ValueError('metadata')
    width,end,n,rules=json.loads(meta)
    if width not in (1,2) or end not in (0,1) or type(n)!=int or not 1<=n<=60000:
        raise ValueError('table shape')
    count=names.count(b',')+1
    if n*count>600000 or body.count(b'\n')+1!=count or len(rules)>8:
        raise ValueError('table limits')
    lines=body.split(b'\n')
    if any(line.count(b',')+1!=n for line in lines): raise ValueError('column length')
    cols=[line.split(b',') for line in lines]
    last=-1
    for rule in rules:
        estimate=prediction(rule,cols,n)
        k=rule[0]
        if k<=last or any(x and not x.startswith(b'!') for x in cols[k]):
            raise ValueError('bad residual')
        last=k
        cols[k]=[x[1:] if x else v for x,v in zip(cols[k],estimate)]
    sep=b'\r\n' if width==2 else b'\n'
    return limit(names+sep+sep.join(b','.join(row) for row in zip(*cols))+(sep if end else b''))


def frame(raw,mode,payload):
    return MAGIC+mode+struct.pack('<II',len(raw),zlib.crc32(raw))+zlib.compress(payload,9)


def decode(blob):
    if blob[:4]!=MAGIC or len(blob)<14 or len(blob)>2*MAX+65536:
        raise ValueError('bad frame')
    length,crc=struct.unpack_from('<II',blob,5)
    if length>MAX or blob[4:5] not in (b'R',b'C'): raise ValueError('invalid header')
    reader=zlib.decompressobj()
    data=reader.decompress(blob[13:],2*MAX+8192)
    if not reader.eof or reader.unused_data: raise ValueError('truncated or excessive data')
    raw=data if blob[4:5]==b'R' else restore(data)
    if len(raw)!=length or zlib.crc32(raw)!=crc: raise ValueError('failed reconstruction')
    return raw


def pack(raw,models=None):
    limit(raw)
    models = MODELS if models is None else models
    original=frame(raw,b'R',raw)
    best=original
    report=dict(raw=len(raw),compressed=len(original),plain_zlib=len(original)-13,
                transposed=None,trials=[],rules=[])
    try:
        header=columns(raw)[2]
        control=frame(raw,b'C',transpose(raw,[]))
    except ValueError:
        control=None
    if control is not None:
        report['transposed']=len(control)
        if len(control)<len(best): best=control
        current=[]
        for model in models[:8]:
            try:
                r=spec(model,header)
                if any(t[0]==r[0] for t in current): continue
                payload=transpose(raw,current+[r])
            except (ValueError,UnicodeError):
                continue
            blob=frame(raw,b'C',payload)
            if decode(blob)!=raw: raise ValueError('invalid candidate')
            report['trials'].append([model['target'],len(blob)])
            if len(blob)<len(best):
                best=blob
                current.append(r)
                report['rules'].append(model['target'])
    if decode(best)!=raw: raise ValueError('round trip')
    report.update(stored=len(best),saved=min(len(original),len(control or original))-len(best))
    return best,report


def export(models,path):
    marker='MODELS = []  # generated relation list'
    src=Path(__file__).read_text(encoding='utf8')
    if MODELS or path.exists(): raise ValueError('choose an unused path')
    path.write_text(src.replace(marker,'MODELS = '+repr(models[:8]),1),encoding='utf8')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['learn','pack','unpack'])
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    if args.source.stat().st_size>2*MAX+65536 or args.output.exists():
        raise ValueError('check input size or choose a new output')
    if args.mode=='learn':
        import relation
        models=[r['model'] for r in relation.discover(relation.load(args.source)) if r.get('errors')==0]
        export(models,args.output)
        print(json.dumps(models))
        return
    raw=args.source.read_bytes()
    if args.mode=='pack':
        result,report=pack(raw)
        print(json.dumps(report))
    else:
        result=decode(raw)
        print('restored',len(result))
    args.output.write_bytes(result)


if __name__=='__main__': main()
