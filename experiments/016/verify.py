from itertools import combinations
import csv,json

def run(n,marks,budget=None):
    state={}
    visited=set()
    p=0j
    direction=1j
    repeated=0
    for t in range(1,(budget or (n*n*100))+1):
        if t==n+1:
            for x,y,s in marks:state[complex(x,y)]=s
        if p in visited:
            repeated+=1
            if repeated==2:prefix=t-n-2
        visited.add(p)
        if len(visited)==n*n:
            return t,(prefix if repeated>1 else n*n-n)
        v=state.get(p,0)
        direction*=(1,-1j,1j,1)[v]
        state[p]=(v+1)%4
        p+=direction
        p=complex(p.real%n,p.imag%n)
    return None,prefix

def motif(n):
    return [(n-1,0,2),(n-2,n-1,2),(n-1,n-1,2)]

if __name__=='__main__':
    for r in json.load(open('random.json')):
        n=r['n']
        assert run(n,r['example'])[0]==r['best']
    for r in json.load(open('prefix.json')):
        n=r['n']
        for m,cap in zip(r['examples'],r['max_fresh']):
            assert run(n,m)[1]==cap
    with open('subsets.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['marks','finish','saved','fresh_before_repeat'])
        for k in range(4):
            for indices in combinations(range(3),k):
                t,p=run(81,[motif(81)[i] for i in indices])
                w.writerow([''.join('ABC'[i] for i in indices) or 'normal',t,6722-t if t else '',p])
    with open('sizes.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['n','normal','two','three','lower_bound'])
        for n in range(3,102):
            normal=n*n+2*n-1
            two=run(n,[(n-1,0,2),(n-1,1,2)])[0]
            three=run(n,motif(n))[0]
            assert two==normal-2 and three==normal-4
            w.writerow([n,normal,two,three,n*n+1])
