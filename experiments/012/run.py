"""Erase one mark at the first wrap. Count first visits, including start."""
from pathlib import Path
import csv

def run(w,h,erase,turn):
    grid=bytearray(w*h)
    seen=set()
    x=y=d=0
    limit=4*w*h
    deadline=w*h+2*h-1
    for t in range(1,limit+1):
        if t==h+1 and erase is not None:
            grid[(-erase % h)*w]=0
        p=y*w+x
        seen.add(p)
        if t==deadline:
            missed=w*h-len(seen)
        if len(seen)==w*h:
            return t,0 if t<=deadline else missed
        d=(d+(0,1,-1,turn)[grid[p]])%4
        grid[p]=(grid[p]+1)%4
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(-1,0,1,0)[d])%h
    return None,missed

if __name__=='__main__':
    with Path(__file__).with_name('runs.csv').open('w',newline='') as f:
        write=csv.writer(f).writerow
        write(['width','height','erased_index','fourth_turn','baseline','finish','missed_at_baseline'])
        for w,h in [(4,5),(5,4),(8,8),(17,13),(13,17),(31,31),(81,81)]:
            for turn in (0,-1,1,2):
                base=w*h+2*h-1
                assert run(w,h,None,turn)==(base,0)
                for i in range(h):
                    finish,missed=run(w,h,i,turn)
                    write([w,h,i,turn,base,finish,missed])
