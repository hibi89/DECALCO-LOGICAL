const fs=require('node:fs'),assert=require('node:assert/strict')
const rows=['w,h,group,count,largest_delay']
function grid(w,h){
 let n=w*h,base=n+w-1
 const seen=new Uint8Array(n),state=new Uint8Array(n),next=new Uint32Array(4*n)
 for(let i=0;i<n;i++){
  next[i*4]=(i+w)%n;next[i*4+1]=(i%w===w-1?i-w+1:i+1)
  next[i*4+2]=(i+n-w)%n;next[i*4+3]=(i%w===0?i+w-1:i-1)
 }
 function simulate(missing){
  seen.fill(0);state.fill(0)
  let p=0,d=0,left=n
  for(let t=1;t<=base+w+2;t++){
   if(t===h+1){
    assert.equal(p,0)
    state.fill(1,1,w-1);state[w-1]=2
    for(let x of missing)state[x]=0
   }
   if(!seen[p]){seen[p]=1;if(--left===0)return t-base}
   const s=state[p];d=(d+(s===1?1:s===2?3:0))&3
   state[p]=(s+1)&3;p=next[4*p+d]
  }
  throw Error(JSON.stringify([w,h,missing]))
 }
 function group(label,stream){
  let count=0,max=0
  for(const missing of stream){
   const d=simulate(missing)
   assert.equal(d,missing.length?Math.max(...missing)+3:0)
   max=Math.max(max,d);count++
  }
  rows.push([w,h,label,count,max].join(','))
 }
 return group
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
function* randoms(){
 let seed=590871
 function r(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
 for(let i=0;i<1000;i++){
  let a=[],p=r()
  for(let x=1;x<=79;x++)if(r()<p)a.push(x)
  yield a
 }
}
for(let w=3;w<=15;w++)for(let h=2;h<=18;h++)grid(w,h)('all',subsets(w))
let big=grid(81,81)
for(let i=1;i<=3;i++)big('k'+i,few(1,i))
big('random',randoms());big('extreme',[[],Array.from({length:79},(_,i)=>i+1)])
fs.writeFileSync('checks.csv',rows.join('\n')+'\n')
console.log(rows.length-1,rows.slice(-5))
