"""Distill a complete bounded cost oracle into a small decision tree."""
from collections import defaultdict


def build(rows,actions,depth=5):
    total=[sum(row[1][j] for row in rows) for j in range(len(actions))]
    if min(total)==0 or not depth:
        return actions[total.index(min(total))]
    winner=None
    for i in range(5):
        bins=defaultdict(lambda:[0]*len(actions))
        for x,c in rows:
            b=bins[x[i]]
            for j,v in enumerate(c): b[j]+=v
        left=[0]*len(actions)
        for k in sorted(bins)[:-1]:
            left=[v+d for v,d in zip(left,bins[k])]
            right=[v-d for v,d in zip(total,left)]
            score=min(left)+min(right)
            if winner is None or score<winner[0]:
                winner=(score,i,k)
    if winner is None or winner[0]>=min(total): return actions[total.index(min(total))]
    _,i,k=winner
    yes=[r for r in rows if r[0][i]<=k]
    no=[r for r in rows if r[0][i]>k]
    return dict(when=[i,k],yes=build(yes,actions,depth-1),no=build(no,actions,depth-1))


def distill(reference,pair,actions):
    rows=[]
    for w in range(2,101):
        for h in range(2,101):
            c=reference(w,h,*pair)
            floor=min(c.values())
            rows.append(((w-h,min(w,h),w,h,h-w),[c[a]-floor for a in actions]))
    baseline=min(sum(row[1][j] for row in rows) for j in range(len(actions)))
    return build(rows,actions),baseline
