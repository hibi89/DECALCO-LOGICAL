"""Q12. Offline route adviser. Costs are in quarter visits, including the starting cell."""
import argparse
import json

FIXED = None  # frozen experiment


def active(w,h,threshold):
    mode,k=threshold
    return (w-h,min(w,h),w,h,h-w)[mode]<=k


def choose(model,w,h):
    while isinstance(model,dict):
        model=model['yes'] if active(w,h,model['when']) else model['no']
    return model


def advise(result,w,h):
    if not all(type(x)==int and 2<=x<=100 for x in (w,h)):
        raise ValueError('width and height must be integers in 2..100')
    if not result['passed']:
        return 'hold'
    return choose(result['model'],w,h)


def layout(action,w,h):
    if action in ('up','east'): return action=='east',{}
    if action=='direct' and w>h:
        return False,{(1 if y%2 else w-1,y+j):1 if y%2 else 2
                      for y in range(h-1) for j in (0,1)}
    a,b=sorted((w,h))
    if action=='sparse' and a>3:
        marks={(a-1,0):2,(a-1,b-1):2,(a-2,b-1):2}
    else:
        marks={(1,0):2}
        for x in range(1,a-1):
            for j in (0,1): marks[x+j,b-1 if x%2 else 0]=1 if x%2 else 2
    if action=='sparse' and w>h:
        return True,{(y,(-x)%h):s for (x,y),s in marks.items()}
    return False,marks


def replay(action,w,h,price,turn):
    east,marks=layout(action,w,h)
    board=bytearray(w*h)
    seen=bytearray(w*h)
    left=w*h
    x=y=0
    d=int(east)
    at=1+(w if east else h)
    for t in range(1,w*h+2*max(w,h)+1):
        if t==at:
            for (i,j),state in marks.items():
                if seen[j*w+i]: raise ValueError('mark on visited cell')
                board[j*w+i]=state
        index=y*w+x
        if not seen[index]:
            left-=1
            seen[index]=1
            if not left:
                return dict(action=action,east=east,visits=t,mark_at=at if marks else None,
                            marks=[[i,j,v] for (i,j),v in marks.items()],
                            cost=4*t+price*len(marks)+turn*east)
        s=board[index]
        d=(d+(0,1,3,0)[s])%4
        board[index]=(s+1)%4
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(1,0,-1,0)[d])%h
    raise ValueError('did not finish')


def report(snapshot,w,h):
    action=advise(snapshot,w,h)
    if action=='hold': return dict(action=action)
    p,t=snapshot['price'],snapshot['turn']
    options={k:replay(k,w,h,p,t) for k in ('up','east','sparse','direct')}
    costs={k:v['cost'] for k,v in options.items()}
    if costs[action]!=min(costs.values()): raise ValueError('advice did not reproduce')
    return dict(options[action],costs=costs,price=p,turn=t,unit='quarter visit',research_only=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=int)
    p.add_argument('h',type=int)
    a=p.parse_args()
    if not FIXED: p.error('use an exported experiment')
    print(json.dumps(report(FIXED,a.w,a.h)))
