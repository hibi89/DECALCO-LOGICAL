"""Direct list implementation, independent of bitset shortcut."""
import csv
from probe import tasks,queue,Counter,docs,Ks,N,write
from random import Random

def direct(jobs,k,t=0,doc='',start=False):
    active=[]
    marks=set(x for x,n in Counter(k for s,q,d in jobs for k in (s,d)).most_common(3)) if start else set()
    pending=list(range(N))
    out=[];loads=0
    for step in range(1,N+1):
        hints=set(active)
        if start and step<=3:hints.update(marks)
        if t==step:hints.add(doc)
        def score(i):
            a,_,b=jobs[i]
            return (a in hints)+(b in hints)
        i=max(pending[:k],key=score)
        pending.remove(i);out.append(i+1)
        for x in jobs[i][::2]:
            if x in active:active.remove(x)
            else:loads+=1
            active.append(x)
            active=active[-4:]
    return loads,out

def verify(row):
    k=int(row['K'])
    jobs=queue(row.get('style','original'),int(row.get('seed',0)))
    for name in ('best','worst'):
        step=int(row[name+'_step'])
        count,order=direct(jobs,k,step,row[name+'_doc'])
        assert count==int(row['base'])-int(row[name]),(k,name,count)
        if step:assert order[step-1]==int(row[name+'_new'])
def main():
    old=list(csv.DictReader(open('../045/summary.csv')))
    rows=list(csv.DictReader(open('original.csv',encoding='utf8')))
    assert len(rows)==len(old)==155
    for row,prior in zip(rows,reversed(old)):
        assert row['K']==prior['K'] and row['base']==prior['original_history'] and row['three']==prior['original_three']
        verify(row)
    print('original extremes OK',flush=True)
    events=list(csv.DictReader(open('events.csv',encoding='utf8')))
    outcomes={(int(r['K']),int(r['step']),int(x)):int(r['gain']) for r in events for x in r['marks'].split('|')}
    rng=Random(51600)
    for _ in range(500):
        k,t,x=rng.choice(Ks),rng.randrange(1,N+1),rng.randrange(len(docs))
        v,_=direct(tasks,k,t,docs[x])
        assert int(rows[k-1]['base'])-v==outcomes.get((k,t,x),0)
    print('500 random cases OK',flush=True)
    for k,t,target in [(131,23,8),(129,25,10)]:
        ref=direct(tasks,k-1,start=True)
        changes=[]
        for doc in docs:
            cost,order=direct(tasks,k,t,doc,True)
            if order[t-1]==target:changes.append((doc,cost,order==ref[1]))
        print(k,t,target,changes)
    print('docs',docs)
if __name__=='__main__':main()
