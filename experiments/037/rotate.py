"""Check the proposed classification on new aspect ratios and turn the entire board."""
import csv,json,random
from collections import Counter
from pathlib import Path
patterns=json.loads(Path('../017-036/grid.json').read_text())['2']
catalog=list(csv.DictReader(open('catalog.csv')))
def simulate(w,h,m,rotation=False):
    # x right, y down. Rotation is clockwise about the origin.
    grid=Counter()
    p=0j
    d=1 if rotation else -1j
    width,height=(h,w) if rotation else (w,h)
    visited=set()
    for t in range(1,w*h+2*h+2*w+2):
        if t==h+1:
            for idx,v in m:
                x,y=idx%5,idx//5
                if x>=3:x+=w-5
                if y>=3:y+=h-5
                grid[complex(y,x) if rotation else complex(x,(-y)%h)]=v
        visited.add(p)
        if len(visited)==w*h:return w*h+2*h-1-t
        d*=(1,1j,-1j,1)[grid[p]%4]
        grid[p]+=1
        p+=d
        p=complex(p.real%width,p.imag%height)
    return None
def predict(i,w,h):
    row=catalog[i-1]
    if row['class']=='R':return int(row['square_gain'])
    if row['class']=='C':return int(row['square_gain'])+2*(h-w)
    return 2*h-3*w-25 if i==49 else 0
seen={(int(x["width"]),int(x["height"])) for x in csv.DictReader(open("checks.csv"))}
r=random.Random(37037)
sizes=r.sample([(w,h) for w in range(10,65) for h in range(10,66) if max(w,h)<=3*min(w,h) and w!=h and (w,h) not in seen and w>48],30)
with open('rotation.csv','w',newline='') as f:
    write=csv.writer(f,lineterminator='\n').writerow
    write(['width','height','faster','rotated_faster','prediction_errors','rotation_differences'])
    for w,h in sizes+[(13,17),(17,13)]:
        scores=[simulate(w,h,m) for m,*_ in patterns]
        rotated=[simulate(w,h,m,True) for m,*_ in patterns]
        errors=sum(((s or 0)>0)!=(predict(i,w,h)>0) for i,s in enumerate(scores,1))
        diff=sum(a!=b for a,b in zip(scores,rotated))
        assert not errors and not diff
        write([w,h,sum((s or 0)>0 for s in scores),sum((s or 0)>0 for s in rotated),errors,diff])
print('rotated',len(sizes)+2)
