def cover(w,h,rule=(0,1,-1,0)):
    grid=bytearray(w*h)
    x=y=d=0
    left=w*h
    trail=set()
    for step in range(1,4*w*h+1):
        j=x+w*y
        if j not in trail:
            left-=1
            trail.add(j)
            if not left:return step
        d=(d+rule[grid[j]])%4
        grid[j]=(grid[j]+1)%4
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(-1,0,1,0)[d])%h

if __name__=='__main__':
    import csv,random,itertools
    from pathlib import Path
    r=random.Random(1101)
    sizes=r.sample(list(itertools.product(range(10,151),range(14,151))),128)
    with Path(__file__).with_name('results.csv').open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow(['width','height','predicted','last_left','last_straight','last_right','last_back','mirror','no_left'])
        for w,h in sizes:
            expected=w*h+2*h-1
            trials=[cover(w,h,(0,1,-1,k)) for k in (-1,0,1,2)]
            mirror=cover(w,h,(0,-1,1,0))
            control=cover(w,h,(0,1,0,0))
            assert trials+[mirror]==[expected]*5
            out.writerow([w,h,expected,*trials,mirror,control])
    assert cover(81,81)==6722
