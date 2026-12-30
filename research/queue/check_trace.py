"""084. Build from public Git metadata once. CI uses numbered observations only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import trace_lab as lab
import forge

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'experiments/084'
REV='93b3dc29247c31a473d2be63da9a97d24503759f'


def capture():
    raw=subprocess.check_output(['git','log','--first-parent','--reverse','--format=%x00%x00',
                                 '--name-only','--no-renames','-z',REV],cwd=ROOT)
    groups=[]
    names={}
    for block in raw.split(b'\0\0\0'):
        files=sorted(p for p in block.strip(b'\0\n').split(b'\0') if p)
        if files: groups.append([names.setdefault(x,len(names)) for x in files])
    expected=int(subprocess.check_output(['git','rev-list','--first-parent','--count',REV],cwd=ROOT))
    assert len(groups)==expected
    return groups


def check():
    path=OUT/'history.json'
    if '--freeze' in sys.argv:
        with path.open('x') as f: json.dump(capture(),f)
    g=json.loads(path.read_bytes())
    if '--git' in sys.argv: assert g==capture()
    print(len(g),sum(map(len,g)),len(set(x for row in g for x in row)))
    choices=[b['chosen'] for b in json.loads((ROOT/'experiments/083/results.json').read_bytes())['blocks']]
    assert tuple(choices)==lab.FROZEN
    results=[]
    for c in (4,8,16):
        record=lab.research(g,c,1)
        lab.verify(record)
        print(c,lab.describe(record))
        rev=lab.split(g,c,1,True)
        original=lab.split(g,c,1)
        for k,pool in lab.pools().items():
            scores=[forge.compare(forge.prepare(original[0]),p) for p in pool]
            assert record['rows'][k]['index']==scores.index(max(scores))
        reverse={k:[lab.measure(case,r['rule']) for case in rev] for k,r in record['rows'].items()}
        if c==8:
            rule=record['rows']['learn']['rule']
            simple=['or','return',['unless','recent','burst']]
            broad=['or','recent','return']
            for case in original+rev:
                assert len({lab.measure(case,p) for p in (rule,simple,broad)})==1
            witness=list(range(8))+[8]*3+list(range(8))+[8]*2
            case=dict(domain='cache',capacity=8,fee=1,items=witness)
            assert [forge.execute(case,witness,p)[0] for p in (None,rule,simple,broad)]==[18,20,20,19]
            with tempfile.TemporaryDirectory() as td:
                folder=Path(td)
                lab.export(record,'learn',folder/'candidate.py')
                (folder/'case.txt').write_text('\n'.join(map(str,witness)),encoding='utf8')
                out=json.loads(subprocess.check_output([sys.executable,'-I','-B','candidate.py','case.txt'],cwd=folder))
                assert out['chosen']=='LRU' and out['cost']==18 and out['trial']==20
        print(reverse)
        results.append(dict(record={k:v for k,v in record.items() if k!='groups'},reverse=reverse))
    dest=OUT/'results.json'
    if '--freeze' in sys.argv:
        with dest.open('x') as f: json.dump(results,f,indent=1)
    assert results==json.loads(dest.read_bytes())


if __name__=='__main__': check()
