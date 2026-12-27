"""Trace each physical move, separately recording first visits."""
from itertools import combinations

def finish(w,h,erased):
    grid=bytearray(w*h)
    seen=set()
    x=y=d=0
    for n in range(1,4*w*h+1):
        if n==h+1:
            for j in erased:
                grid[((1-j)%h)*w]=0
        p=y*w+x
        seen.add(p)
        if len(seen)==w*h:
            return n
        d=(d+(0,1,-1,0)[grid[p]])%4
        grid[p]=(grid[p]+1)%4
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(-1,0,1,0)[d])%h
    raise RuntimeError((w,h,erased))

if __name__=='__main__':
    for s in [(),(1,2),(10,41),(20,31),(1,9,41),(1,10,41),(39,40,41),(1,41,81),(79,80,81)]:
        t=finish(81,81,s)
        print(s,sum(s),t,t-6722)

    import gzip,csv
    from pathlib import Path
    root=Path(__file__).resolve().parent
    observed=set()
    with gzip.open(root/'runs.csv.gz','rt') as f:
        for row in csv.DictReader(f):
            marks=tuple(int(row[k]) for k in 'abc' if row[k])
            assert int(row['visits'])==6722+max(marks)
            assert marks not in observed
            observed.add(marks)
    assert observed==set(combinations(range(1,82),2))|set(combinations(range(1,82),3))
    count=0
    with (root/'small.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['width','height','erased_count','cases','sum_matches','max_matches'])
        for w in range(2,11):
            for h in range(2,11):
                base=finish(w,h,())
                assert base==w*h+2*h-1
                for k in range(1,h+1):
                    cases=hits=0
                    for marks in combinations(range(1,h+1),k):
                        delay=finish(w,h,marks)-base
                        hits+=int(delay==sum(marks))
                        assert delay==max(marks)
                        cases+=1
                    write([w,h,k,cases,hits,cases])
                    count+=cases
    print('nonempty subsets tested:',count)
