import json
from pathlib import Path
d=json.load(open('runs.json'))
p=json.load(open('paths.json'))
w=json.load(open('worlds.json'))
assert len(p)==64 and len(w)==24
for i,(seed,cells,a,b) in enumerate(p):
    for j,path in enumerate([a,b]):
        assert len(path)==601 and set(path)<=set(cells)
        assert abs(len(set(path))*100/len(cells)-d['final'][2][j][i][0])<1e-8
    if len(set(b))>len(set(a)):print('win',seed,len(set(a)),len(set(b)),len(cells))
for k,(rule,n,end) in enumerate(w):
    board=[0]*6561
    pos=40+40j; delta=-1j; seen=set()
    for step in range(10000):
        j=int(pos.real+81*pos.imag)
        prev=len(seen)
        seen.add(j)
        if len(seen)==6561 and prev<6561:print("full at",step+1)
        delta*=1j**rule[board[j]]
        board[j]=(board[j]+1)%4
        pos+=delta;pos=complex(pos.real%81,pos.imag%81)
    assert n==len(seen) and ''.join(map(str,board))==end
assert len(d['007'][0])==32
print('OK')
Path('replay.html').write_text(Path('viewer.tpl').read_text(encoding='utf8').replace('PATHDATA',json.dumps(p,separators=(',',':'))).replace('WORLDDATA',json.dumps([v[:2] for v in w])),encoding='utf8')

