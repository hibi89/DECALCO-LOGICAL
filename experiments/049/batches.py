"""Read the CPython standard library as inert syntax. Does not import inspected modules."""
import ast,csv,sys,sysconfig,random
from pathlib import Path
from time import perf_counter_ns
from statistics import median,mean
def write(name,rows):
    with open(name+'.csv','w',encoding='utf8',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        wr.writeheader();wr.writerows(rows)
def load():
    base=Path(sysconfig.get_path('stdlib'))
    src={p.stem:p.read_bytes() for p in sorted(base.glob('*.py')) if p.stem in sys.stdlib_module_names}
    edges=[]
    for name,body in src.items():
        tree=ast.parse(body)
        nodes=[node for node in ast.walk(tree) if isinstance(node,(ast.Import,ast.ImportFrom))]
        for node in sorted(nodes,key=lambda n:(n.lineno,n.col_offset)):
            if isinstance(node,ast.Import):refs=[a.name for a in node.names]
            elif node.level:continue
            else:refs=[node.module]
            for ref in refs:
                k=ref.split('.')[0]
                if k in src and k!=name:edges.append((name,k))
    return src,edges

def plan(seq,c,method):
    n=len(seq)
    if method=='lru':return [n]
    if method=='pair':return list(range(2,n,2))+[n]
    if method=='long':
        ends=[];seen=set()
        for i,x in enumerate(seq):
            if x not in seen and len(seen)==c:
                ends.append(i);seen.clear()
            seen.add(x)
        return ends+[n]
    assert method=='dp'
    cache={};cost=[0]+[n+1]*n;prev=[None]*(n+1)
    for i,x in enumerate(seq):
        seen=set();add=0
        for j in range(i,n):
            y=seq[j]
            if y not in seen:
                if len(seen)==c:break
                seen.add(y);add+=y not in cache
            if cost[j+1]>cost[i]+add:
                cost[j+1]=cost[i]+add;prev[j+1]=i
        cache.pop(x,None)
        cache[x]=True
        if len(cache)>c:del cache[next(iter(cache))]
    ends=[]
    while n:
        ends.append(n);n=prev[n]
    return ends[::-1]

def run(seq,c,method,src=None,verify=False):
    ends=plan(seq,c,method)
    cache={};start=reads=0;expected={};finger=[]
    for end in ends:
        batch=seq[start:end]
        if method!='lru':
            if verify:assert len(set(batch))<=c
            for x in batch:
                if x in cache:cache[x]=cache.pop(x)
        for x in batch:
            if x in cache:v=cache.pop(x)
            else:
                if len(cache)==c:del cache[next(iter(cache))]
                v=ast.parse(src[x]) if src else 1
                reads+=1
            cache[x]=v
            if src:finger.append(len(v.body))
            if verify:
                expected.pop(x,None);expected[x]=True
                if len(expected)>c:del expected[next(iter(expected))]
        if verify:assert tuple(cache)==tuple(expected)
        start=end
    assert start==len(seq)
    return reads,tuple(cache),finger

methods=['lru','pair','long','dp']
def measure(edges):
    rows=[]
    for seed in [0,*range(54000,54100)]:
        a=list(edges)
        if seed:random.Random(seed).shuffle(a)
        seq=[k for pair in a for k in pair]
        for c in [2,4,8,16,32]:
            costs=[run(seq,c,m,verify=True)[0] for m in methods]
            assert costs[0]>=max(costs) and costs[-1]<=min(costs)
            rows.append(dict(seed=seed,cap=c,**dict(zip(methods,costs))))
    write('cost',rows)
    for c in [2,4,8,16,32]:
        group=[row for row in rows if row['cap']==c]
        print(group[0],[round(mean(r[m] for r in group[1:]),2) for m in methods],flush=True)
def timing(src,edges):
    seq=[k for pair in edges for k in pair];times=[];ref=None
    for t in range(10):
        order=list(methods);random.Random(55000+t).shuffle(order)
        for m in order:
            begin=perf_counter_ns()
            reads,final,finger=run(seq,8,m,src)
            ms=(perf_counter_ns()-begin)/1e6
            if ref is None:ref=final,finger
            assert ref==(final,finger)
            if t:times.append(dict(trial=t,method=m,reads=reads,ms=ms))
            print(t,m,reads,round(ms,1),flush=True)
    write('time',times)
    for m in methods:print(m,median(r['ms'] for r in times if r['method']==m))
if __name__=='__main__':
    src,edges=load()
    print(sys.version.split()[0],len(src),len(edges),len(set(edges)),flush=True)
    if 'time' in sys.argv:timing(src,edges)
    else:
        write('edges',[dict(source=a,target=b) for a,b in edges])
        measure(edges)
