"""DLS1/DLT1 verification including an independent decoder and a fresh process."""
import json
import random
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path
import sequence as seq


def independent(blob):
    if blob.startswith(b'DLT1'):
        return list(map(int,zlib.decompress(blob[4:]).split(b',')))
    l = blob[8]
    coeff = {0:1}
    for lag in blob[9:9+l]:
        for j,a in list(coeff.items()):
            coeff[j+lag] = coeff.get(j+lag,0)-a
    raw = zlib.decompress(blob[13+l:])
    values = []
    for (y,) in struct.iter_unpack('<q',raw):
        values.append(y-sum(a*values[-k] for k,a in coeff.items() if k and len(values)>=k))
    return values


def check():
    rng = random.Random(87154)
    for n in [1,2,63,257,2048]:
        xs = [rng.randint(-seq.MAX_ABS,seq.MAX_ABS) for _ in range(n)]
        for ops in [[],[1],[255],[22,14],[1]*6,[1,3,7,7]]:
            blob = seq.encode(xs,ops)
            assert independent(blob)==seq.decode(blob)==xs
            for bad in (blob[:-1],blob+b'!',blob[:8]+b'\xff'+blob[9:],
                        blob[:-1]+bytes([blob[-1]^1])):
                try: seq.decode(bad)
                except (ValueError,zlib.error): pass
                else: raise AssertionError('corruption accepted')
    for case in [[True],[],[2**46]]:
        try: seq.encode(case,[1])
        except ValueError: pass
        else: raise AssertionError('bad input')
    xs = [(-1)**i*seq.MAX_ABS for i in range(2048)]
    assert independent(seq.encode(xs,[1]*6))==xs
    source = [rng.randrange(1000) for i in range(17)]*90
    op,trace = seq.discover(source)
    assert (op,trace)==seq.discover(source)
    assert independent(seq.decimal(source))==source
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        cli = Path(seq.__file__).resolve()
        (folder/'train.json').write_text(json.dumps(source),encoding='utf8')
        test = source[::-1]+[3,-18,0]
        (folder/'test.json').write_text(json.dumps(test),encoding='utf8')
        def call(path,*args):
            return subprocess.check_output([sys.executable,'-I','-B',str(path),*args],cwd=folder)
        call(cli,'learn','train.json','model.py')
        report = json.loads(call('model.py','pack','test.json','data.dls'))
        call(cli,'unpack','data.dls','restored.json')
        assert json.loads((folder/'restored.json').read_text())==test
        assert report['stored']<=min(report['controls'])
        assert independent((folder/'data.dls').read_bytes())==test
    print('PASS: DLS1/DLT1, polynomial decoder, bounds, damage, transfer, round-trip')


if __name__=='__main__': check()
