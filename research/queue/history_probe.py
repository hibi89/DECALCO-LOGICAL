"""Public file-change sequence as a proxy. Does not measure actual reads."""
import subprocess
import tracemalloc
from pathlib import Path
from time import perf_counter
import forge
from check_forge import verify

REF = 'fe77dab57f13fb9a1be870e172a34484a118187c'


def corpus():
    raw = subprocess.check_output(['git','-c','core.quotePath=true','log','--reverse',
                                  '--format=','--name-only',REF],cwd=Path(__file__).resolve().parent)
    tokens = [x for x in raw.splitlines() if x]
    table = {x:i for i,x in enumerate(dict.fromkeys(tokens))}
    return [table[x] for x in tokens]


def main():
    seq = corpus()
    cut = len(seq)*2//3
    print('events, ids, split',len(seq),len(set(seq)),cut)
    pool = forge.generate(87,[], 'random',24)
    for c in (4,8,16):
        base = dict(domain='cache',capacity=c,fee=1)
        train = forge.prepare(dict(base,items=seq[:cut]))
        before = perf_counter()
        rule = max(pool,key=lambda e:(forge.compare(train,e),-len(str(e))))
        elapsed = perf_counter()-before
        case = dict(base,items=seq[cut:])
        result = verify(case,rule)
        tracemalloc.start()
        forge.compare(forge.prepare(case),rule,True)
        _,peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(c,rule,'train saving',forge.compare(train,rule),'base trial fee final',
              result['base'],result['trial'],result['fee'],result['final'],
              'search_ms',round(elapsed*1000,2),'peak_bytes',peak)


if __name__=='__main__': main()
