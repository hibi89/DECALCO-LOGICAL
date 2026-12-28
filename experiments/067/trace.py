def trace(w,h,k,cap):
 a=bytearray(w*h);seen=bytearray(w*h);left=w*h;x=y=d=0
 hits=[]
 for i in range(1,cap+1):
  if i==h+1:a[k]=a[w-1]=2
  j=x+w*y
  if not seen[j]:
   seen[j]=1;left-=1
   if left==0:return i,hits
  old=d
  if a[j]==1:d=(d+1)%4
  elif a[j]==2:d=(d-1)%4
  a[j]=(a[j]+1)%4
  if old!=d and y==0:hits.append((i,x,a[j],old,d))
  x=(x+(0,1,0,-1)[d])%w;y=(y+(1,0,-1,0)[d])%h
 return None,hits
if __name__=='__main__':
 import csv
 out=csv.writer(open('results.csv','w',newline=''));out.writerow(['w','h','k','finish','visits_after_blank_baseline','bottom_turns'])
 for w,h in [(17,15),(19,15),(23,16),(31,24),(41,39),(61,20)]:
  baseline=w*h+2*w
  for k in range(9,w-7):
   finish,hits=trace(w,h,k,baseline*3)
   out.writerow([w,h,k,finish,finish-baseline,len(hits)])
 print('done')
