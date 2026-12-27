"""Post-hoc: keep links from one source together while shuffling source blocks."""
from sweep import *
blocks={}
for job in tasks:blocks.setdefault(job[0],[]).append(job)
results=[]
for seed in range(50000,50400):
    jobs=[job for group in ordered(list(blocks.values()),seed) for job in group]
    for k in [155,131,130,128,22,9,1]:
        a,x,_=choose(jobs,k,False)
        b,y,_=choose(jobs,k,True)
        results.append(dict(seed=seed,K=k,history=a,three=b,delta=a-b,late=x-y))
write('blocks',results)
for k in [155,131,130,128,22,9,1]:
    vals=[r['delta'] for r in results if r['K']==k]
    print(k,mean(vals),round(3.6*stdev(vals)/20,3),sum(v>0 for v in vals),vals.count(0),sum(v<0 for v in vals))
