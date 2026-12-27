const fs=require('node:fs'),assert=require('node:assert/strict')
const rows=['width,height,group,count,cut,mean_lower,maximum_lower,maximum_missing,protected_mean,protected_max,better,tie,worse']
const cap=1000000
function grid(w,h){
 let n=w*h,base=n+w-1
 const seen=new Uint8Array(n),state=new Uint8Array(n),next=new Uint32Array(4*n)
 for(let i=0;i<n;i++){
  next[i*4]=(i+w)%n;next[i*4+1]=(i%w===w-1?i-w+1:i+1)
  next[i*4+2]=(i+n-w)%n;next[i*4+3]=(i%w===0?i+w-1:i-1)
 }
 function simulate(missing,safe){
  seen.fill(0);state.fill(0);state.fill(1,1,w-1)
  state[w-1]=safe?2:0
  for(let x of missing)state[x]=0
  let p=0,d=0,left=n
  for(let t=1;t<=cap;t++){
   if(!seen[p]){seen[p]=1;if(!--left)return t-base}
   const s=state[p];d=(d+(s===1?1:s===2?3:0))&3
   state[p]=(s+1)&3;p=next[4*p+d]
  }
  return cap+1-base
 }
 return function group(label,stream){
  let count=0,max=-1,total=0,totalSafe=0,smax=0,cut=0,win=0,tie=0,loss=0,worst=[]
  for(const missing of stream){
   const d=simulate(missing,false),safe=simulate(missing,true)
   assert.equal(safe,missing.length?Math.max(...missing)+3:0)
   if(d>max){max=d;worst=missing}
   if(d+base>cap)cut++
   count++;total+=d;totalSafe+=safe;smax=Math.max(smax,safe)
   if(safe<d)win++;else if(safe===d)tie++;else loss++
  }
  rows.push([w,h,label,count,cut,total/count,max,worst.join('|'),totalSafe/count,smax,win,tie,loss].join(','))
  if(w===81)console.log(rows.at(-1))
 }
}
function* subsets(w){
 for(let i=0;i<(1<<(w-2));i++){
  let a=[];for(let x=1;x<w-1;x++)if((1<<(x-1))&i)a.push(x)
  yield a
 }
}
function* few(start,n,a=[]){
 if(!n){yield a;return}
 for(let i=start;i<=79;i++)yield* few(i+1,n-1,[...a,i])
}
let seed=60087
function* sample(p){
 for(let i=0;i<5000;i++){
  const a=[]
  for(let j=1;j<=79;j++){
   seed=(Math.imul(1664525,seed)+1013904223)>>>0
   if(seed/4294967296<p)a.push(j)
  }
  yield a
 }
}
for(let w=5;w<=14;w++)for(let h=w;h<=16;h++){
 const g=grid(w,h)
 g('last',[[]]);g('all',subsets(w))
}
let big=grid(81,81)
for(let i=0;i<=3;i++)big('k'+i,few(1,i))
for(const p of [.01,.05,.25,.5,.75,.95])big('q'+p,sample(p))
big('empty',[Array.from({length:79},(_,i)=>i+1)])
fs.writeFileSync('end.csv',rows.join('\n')+'\n')
