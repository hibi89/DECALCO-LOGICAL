"""Check full table restoration, fallback, exception handling and isolated tool."""
from pathlib import Path
import subprocess
import tempfile
import random
import sys
import zlib
import codec_lab
import tablecodec as tc
import tables


def check():
    base=tables.BASE/'experiments'
    fixtures=['040/compare','067/results','046/batch-51000','011/results']
    for case in fixtures:
        assessment=codec_lab.assess(base/(case+'.csv'),87)
        print(case,assessment.get('passed'),assessment.get('results',{}).get('stored'))
    example=codec_lab.assess(base/'040/compare.csv',87)
    assert example['passed']
    models=example['models']
    rng=random.Random(73)
    test=[b'',b'a',b'a,b\n1,"1,2"\n',b'\x00\xff\n',b'a,b\n1,2\n3',
          b'a\r\nb\r\n',b'a,b\n1,2\r\n3,4\n']
    for sep in [b'\n',b'\r\n']:
        for end in [b'',sep]:
            rows=[b'width,height,up,east']
            for i in range(300):
                w,h=rng.randrange(3,111),rng.randrange(10,74)
                up=str(w*h+2*h-1) if i%10 else rng.choice(['','!',' 12','001','-9','n/a'])
                rows.append(f'{w},{h},{up},{w*h+2*w-1}'.encode())
            raw=sep.join(rows)+end
            test.append(raw)
            encoded,stats=tc.pack(raw,models)
            assert stats['saved']>0 and tc.decode(encoded)==raw
    for raw in test:
        blob,stats=tc.pack(raw,models)
        assert tc.decode(blob)==raw
        for invalid in (blob[:-1],blob+b'!',blob[:7]+bytes([blob[7]^1])+blob[8:]):
            try: tc.decode(invalid)
            except (ValueError,zlib.error): pass
            else: raise AssertionError('invalid frame accepted')
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        tc.export(models,folder/'rule.py')
        (folder/'input.csv').write_bytes(test[-1])
        for mode,src,dst in [('pack','input.csv','packed'),('unpack','packed','out.csv')]:
            subprocess.check_output([sys.executable,'-I','-B','rule.py',mode,src,dst],cwd=folder)
        assert (folder/'out.csv').read_bytes()==test[-1]
    print('PASS: holdout, standalone, LF/CRLF, exceptions, damaged data, literal mode')


if __name__=='__main__': check()
