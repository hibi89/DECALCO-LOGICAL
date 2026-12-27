from verify import verify
from probe import Ks,N,docs,write
from statistics import mean
import csv
rows=list(csv.DictReader(open('batch-51000.csv',encoding='utf8')))
assert len(rows)==len(set((r['seed'],r['style'],r['K']) for r in rows))==8800
out=[]
for style in ('shuffle','blocks'):
    for k in Ks:
        group=[r for r in rows if r['style']==style and int(r['K'])==k]
        assert {int(r['seed']) for r in group}==set(range(51000,51400))
        for r in group:
            assert sum(int(r[x]) for x in ['win','tie','loss'])==N*len(docs)
            if int(r['seed'])%100==0:verify(r)
        n=len(docs)*N
        avg=lambda field:mean(int(r[field]) for r in group)
        row=dict(style=style,K=k,base=avg('base'),initial_gain=round(avg('base')-avg('three'),5),
                 best=avg('best'),worst=avg('worst'),uniform_gain=round(avg('gain_sum')/n,6),
                 best_beats_three=sum(int(r['base'])-int(r['best'])<int(r['three']) for r in group),
                 winning_fraction=round(avg('win')/n,6),positive_after_charge=round(avg('netwin')/n,6))
        out.append(row)
        if k in [22,130,155]:print(row)
write('batch_summary',out)
