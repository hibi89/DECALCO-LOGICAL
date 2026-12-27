const fs=require('node:fs'),assert=require('node:assert/strict')
function test(w,h){
 const n=w*h,deadline=n+2*h-1
 const base=new Uint8Array(n),past=new Uint8Array(n),state=new Uint8Array(n),seen=new Uint8Array(n)
 const move=new Uint32Array(4*n)
 for(let p=0;p<n;p++){
  move[4*p]=(p+w)%n
  move[4*p+1]=p%w===w-1?p-w+1:p+1
  move[4*p+2]=(p+n-w)%n
  move[4*p+3]=p%w===0?p+w-1:p-1
 }
 const turn=[0,1,3,0]
 function suffix(t,p,d,left,v){
  state.set(base);seen.set(past)
  state[p]=v
  for(let i=t;i<=deadline;i++){
   if(!seen[p]){seen[p]=1;if(--left===0)return i}
   if(i+left>deadline)return Infinity
   const z=state[p]
   d=(d+turn[z])&3;state[p]=(z+1)&3;p=move[4*p+d]
  }
  return Infinity
 }
 const rows=['initial','fresh','repeat'].map(type=>({w,h,type,trials:0,faster:0,equal:0,slower:0,best:Infinity,ways:0,first:''}))
 let p=0,d=0,left=n
 for(let t=1;t<=deadline;t++){
  const row=rows[t<=h?0:past[p]?2:1]
  if(!past[p]&&left===1){assert.equal(t,deadline);break}
  for(let v=0;v<4;v++){
   if(v===base[p])continue
   let r=suffix(t,p,d,left,v)
   row.trials++
   if(r<deadline)row.faster++
   else if(r===deadline)row.equal++
   else row.slower++
   if(r<row.best){row.best=r;row.ways=0;row.first=[t,p%w,Math.floor(p/w),base[p],v].join(':')}
   if(r===row.best&&r<Infinity)row.ways++
  }
  if(!past[p]){past[p]=1;left--}
  const z=base[p];d=(d+turn[z])&3;base[p]=(z+1)&3;p=move[4*p+d]
 }
 assert.equal(rows.reduce((s,r)=>s+r.trials,0),3*(deadline-1))
 return rows
}
let out=[]
for(let w=2;w<=20;w++)for(let h=2;h<=20;h++)out.push(...test(w,h))
for(let [w,h] of [[41,81],[81,41],[81,81],[80,80],[13,268],[268,13],[127,128],[128,127]]){
 const r=test(w,h)
 console.log(w,h,r.map(x=>[x.faster,x.best,x.first]))
 out.push(...r)
}
const table=[Object.keys(out[0]).join(',')].concat(out.map(o=>Object.values(o).join(',')))
fs.writeFileSync('out.csv',table.join('\n')+'\n')
