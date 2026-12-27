"""Independent checks of grid transfer, aggregation and saved replay rows."""
import json,itertools,random,statistics
from collections import Counter
def read(name):
    with open(name+'.json',encoding='utf8') as f:return json.load(f)
def saved(n,marks):
    state={}; visited=set()
    p=0j; heading=1j
    for i in range(1,n*n+2*n):
        if i==n+1:
            for x,y,s in marks: state[x+y*1j]=s
        visited.add(p)
        if len(visited)==n*n:return n*n+2*n-1-i
        if i+n*n-len(visited)>=n*n+2*n:return -1
        s=state.get(p,0)
        heading*=(1,-1j,1j,1)[s]
        state[p]=(s+1)%4
        p+=heading
        p=complex(p.real%n,p.imag%n)
    return -1
grid=read('grid')
assert len(grid['1'])==6 and len(grid['4'])==2163
assert sum(r[1]==160 for r in grid['4'])==1
assert len(grid['2'])==142
for marks,gain,other in grid['2']:
    xy=[(p%5,p//5,s) for p,s in marks]
    assert saved(5,xy)>0
    assert saved(81,[(x+76*(x>=3),y+76*(y>=3),s) for x,y,s in xy])==gain
assert all(r[1]==r[2]==r[3] and r[1]!=r[4] for r in grid['6'])
robots=read('robots')
assert [sum(c) for c in zip(*robots['16'])]==[0,150,150,143,0]
assert all(len(robots[str(i)])==16 for i in range(7,11))
design=read('design')
assert len(design['synergies'])==1 and len(design['11'])==500
assert len(read('repeat'))==1200 and len(design['20'])==400
assert all(1<=a<=126 and 1<=b<=125 for a,b in design['11'])
assert [sum(c) for c in zip(*read('ledger'))]==[300,0]
assert [len(read('votes')[str(i)]) for i in [12,13,15]]==[60,60,600]
assert [len(read('systems')[str(i)]) for i in [17,18,19]]==[8,200,100]
print('passed')
