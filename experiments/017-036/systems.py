"""Short-term storage, dispatch and refresh traces. Times in synthetic units."""
import numpy as np
from statistics import mean
import json,bisect,random,math
R=random.Random
def memory(seed,rule):
    x=np.random.default_rng(seed).integers(0,2,(4096,40),dtype=np.uint8)
    cells=np.zeros((len(x),16),dtype=np.uint8)
    for v in x.T:
        if rule is None:
            cells=np.roll(cells,1,axis=1)
        else:
            pattern=np.roll(cells,1,axis=1)*4+cells*2+np.roll(cells,-1,axis=1)
            cells=(rule>>pattern)&1
        cells[:,0]=v
    z=np.column_stack((cells,np.ones(len(x))))
    y=x[:,[-1,-2,-5,-9,-16,-17,-25]]
    weights=np.linalg.lstsq(z[:2048],y[:2048],rcond=None)[0]
    return ((z[2048:]@weights>=.5)==y[2048:]).mean(axis=0).tolist()
def queue(seed,mark):
    r=R(seed)
    end=[0.]*4;stain=[0.]*4
    t=0;wait=[]
    for i in range(200):
        gap=r.expovariate(1)
        t+=gap
        stain=[s*math.exp(-gap/10) for s in stain]
        avail=[max(t,x) for x in end]
        j=min(range(4),key=lambda k:avail[k]+mark*stain[k])
        wait.append(avail[j]-t)
        job=r.choice([1,2,3,7])
        duration=job*(3 if j==(i//50)%4 else 1)
        end[j]=avail[j]+duration
        stain[j]+=max(duration-job,0)
    return max(end),max(wait)
def refresh(seed):
    r=R(seed)
    schedules=[list(range(20,20001,20)),[i*20+r.randint(1,20) for i in range(999)]+[20000]]
    changes=[[r.randrange(20000) for _ in range(1000)],[20*i+1 for i in range(1000)]]
    return [[sorted(a[bisect.bisect_left(a,t)]-t for t in edits)[949] for a in schedules] for edits in changes]
out={'17':[[memory(i,rule) for rule in [None,30,90,110]] for i in range(170,178)],
     '18':[[queue(i,m) for m in [0,1]] for i in range(18000,18200)],
     '19':[refresh(i) for i in range(19000,19100)]}
for k,a in out.items():
    print(k,np.round(np.mean(a,axis=0),4))
json.dump(out,open('systems.json','w'))
