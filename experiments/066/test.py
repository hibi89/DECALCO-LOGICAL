def walk(w,h,k,cap):
    a=bytearray(w*h)
    seen=bytearray(w*h)
    left=w*h
    x=y=d=0
    for i in range(1,cap+1):
        if i==h+1:
            assert x==y==0
            a[k]=a[w-1]=2
        j=x+w*y
        if not seen[j]:
            seen[j]=1
            left-=1
            if left==0:
                return i
        d=(d+(0,1,-1,0)[a[j]])%4
        a[j]=(a[j]+1)%4
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(1,0,-1,0)[d])%h

if __name__=='__main__':
    import random,csv,sys
    rng=random.Random(20261228)
    cols=csv.writer(sys.stdout,lineterminator='\n')
    cols.writerow(['group','w','h','k','predicted','observed_or_timeout','match'])
    def check(group,w,h,k):
        t=w*h+26*w+376-23*k if k!=w-1 else w*h+2*w
        got=walk(w,h,k,2*t)
        cols.writerow([group,w,h,k,t,got or 'timeout',int(t==got)])
    widths=[w for w in range(19,51) if w not in (23,30,31,40)]
    for group,sizes in [
        ('grid',[(w,h) for w in widths for h in (15,16,24,39)]),
        ('random',rng.sample([(w,h) for w in range(52,101) for h in range(25,101)
                              if w not in (60,70,80,81)],40)),
        ('short',[(w,14) for w in widths])]:
        for w,h in sizes:
            for k in range(9,w-7):
                check(group,w,h,k)
            if group!='short':
                check('left',w,h,8)
                check('right',w,h,w-7)
                check('end_only',w,h,w-1)
