"""Enumerate path prefixes up to the first revisit after the mandatory wrap."""
import json
def exact(n,limit=3):
    # Start at the first forced revisit. Reflection makes west and east equivalent.
    used=bytearray(n*n)
    for i in range(0,n*n,n):used[i]=1
    best=[0]*(limit+1)
    examples=[None]*(limit+1)
    counts=[0]*(limit+1)
    directions=[(1,0),(0,-1),(-1,0),(0,1)]
    def extend(x,y,d,marks,length):
        k=len(marks)
        counts[k]+=1
        add=[]
        dx,dy=directions[d]
        while True:
            x=(x+dx)%n;y=(y+dy)%n
            p=y*n+x
            if used[p]:break
            used[p]=1;add.append(p);length+=1
            if k<limit:
                for value in (1,2):
                    extend(x,y,(d+(1 if value==1 else -1))%4,marks+[(x,y,value)],length)
        if length>best[k]:
            best[k]=length;examples[k]=marks
        for p in add:used[p]=0
    extend(0,0,0,[],0)
    return dict(n=n,branches=counts,max_fresh=best,examples=examples)
if __name__=='__main__':
    results=[exact(n) for n in [3,4,5,8,81]]
    print(results[-1])
    with open('prefix.json','w') as f:json.dump(results,f,indent=2)
