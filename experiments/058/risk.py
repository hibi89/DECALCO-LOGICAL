import json,csv,math,sys
sys.path.insert(0,'../038')
from routes import run
from pathlib import Path
s=json.loads(Path('subsets.json').read_text())
a=s['visits']
m=s['marks']
for i,v in enumerate(a):
    assert run(81,81,{(x,y):z for j,(x,y,z) in enumerate(m) if i&(1<<j)},2000000)[0]==v
def expected(q,dup=-1):
    p=[q*q if j==dup else q for j in range(3)]
    return sum(v*math.prod(1-x if i&(1<<j) else x for j,x in enumerate(p)) for i,v in enumerate(a))
def delay(q):return sum((j+3)*q*(1-q)**(79-j) for j in range(1,80))
def root(f):
    lo,hi=0,.01
    assert f(lo)<0 and f(hi)>0
    for _ in range(60):
        m=(lo+hi)/2
        if f(m)>0:hi=m
        else:lo=m
    return (lo+hi)/2
print(root(lambda q:expected(q)+3-6722),root(lambda q:delay(q)-1))
with open('risk.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['q','cost87','double_A','double_B','double_C','last_guaranteed_80'])
    for q in [0,1e-6,1e-5,1e-4,1e-3,.01,.05,.1,.5,1.0]:
        w.writerow([q,expected(q)+3,*[expected(q,i)+4 for i in [0,2,1]],6721+delay(q)])
