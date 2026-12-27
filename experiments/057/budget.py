"""First-touch turn plan, returned in a coordinate system with +y as heading."""
import csv
def design(a,b,budget):
    if not all(type(x) is int for x in (a,b,budget)) or not 2<=a<=b or budget<0:
        raise ValueError('use integer 2 <= a <= b and budget >= 0')
    k=min(budget,2*a-2)
    if k==0:return b,a,{}
    if k==1 and a>=3:return b,a,{(0,a-1):1}
    if k==2 and a>=4:return b,a,{(b-1,a-2):2,(b-1,a-1):2}
    if k==2*a-2:
        marks={}
        for i in range(a-1):
            y,z=(b-1,1) if i%2==0 else (0,2)
            marks[i,y]=marks[i+1,y]=z
        return a,b,marks
    if k<a-1:
        p=k-3
        marks={(i,0):1 for i in range(1,p+1)}
        marks[a-1,0]=marks[a-1,b-1]=marks[a-2,b-1]=2
        return a,b,marks
    p=2*a-3-k
    marks={(i,0):1 for i in range(1,p+1)}
    marks[p+1,0]=2
    for i in range(p+1,a-1):
        y,z=(b-1,1) if (i-p)%2 else (0,2)
        marks[i,y]=marks[i+1,y]=z
    return a,b,marks

def target(a,b,k):
    if k<min(a-1,3):return a*b+2*a-1-k
    return max(a*b,a*b+2*a-2-k)

def replay(w,h,marks,record=False):
    state=bytearray(w*h);seen=bytearray(w*h)
    for (x,y),val in marks.items():
        assert 0<=x<w and 0<=y<h and val in (1,2)
        state[y*w+x]=val
    x=y=d=turns=used=0;left=w*h;history=[]
    for t in range(1,w*h+2*max(w,h)+2):
        z=x+y*w;v=state[z]
        if record:history.append((x,y,v))
        if not seen[z]:
            seen[z]=1;left-=1
            if left==0:
                assert used==len(marks)
                return t,turns,history
            if v:used+=1
        state[z]=(v+1)&3
        if v==1:d=(d+1)&3;turns+=1
        if v==2:d=(d-1)&3;turns+=1
        x=(x+(0,1,0,-1)[d])%w
        y=(y+(1,0,-1,0)[d])%h
    raise AssertionError('incomplete')
def check():
    cases=[(a,b) for a in range(2,33) for b in range(a,49)]+[(41,81),(81,81),(13,268),(127,128)]
    count=0
    with open('checked.csv','w',newline='') as f, open('square.csv','w',newline='') as g:
        wr=csv.writer(f,lineterminator='\n');sq=csv.writer(g,lineterminator='\n')
        wr.writerow(['a','b','checked_budgets','first_net_gain','first_no_repeat'])
        sq.writerow(['budget','used','visits','repeats','turns','total'])
        for a,b in cases:
            for k in range(2*a):
                w,h,m=design(a,b,k)
                t,r,_=replay(w,h,m)
                assert len(m)==min(k,2*a-2) and t==target(a,b,k),(a,b,k,t)
                assert r>=2*a-2 and t-a*b+len(m)>=r
                if k>=min(a-1,3):assert r==2*a-2
                if a==b==81:sq.writerow([k,len(m),t,t-a*b,r,t+len(m)])
                count+=1
            wr.writerow([a,b,2*a,min(a-1,3),2*a-2])
    print(len(cases),count)
if __name__=='__main__':check()
