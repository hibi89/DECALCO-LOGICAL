const fs=require('node:fs'),assert=require('node:assert/strict')
const p=JSON.parse(require('node:child_process').execFileSync('python',['-B','export.py'],{encoding:'utf8'}))
const prior=require('../039/marks.json')
const W=81,N=W*W,cap=2000000
const dst=new Uint16Array(4*N)
for(let i=0;i<N;i++){
 dst[i*4]=(i+W)%N;dst[i*4+2]=(i+N-W)%N
 dst[i*4+1]=i%W===W-1?i-W+1:i+1
 dst[i*4+3]=i%W===0?i+W-1:i-1
}
const seen=new Uint8Array(N),state=new Uint8Array(N)
function run(m,omit=-1){
 seen.fill(0);state.fill(0)
 m.forEach(([x,y,v],j)=>{if(omit!==j)state[x+W*y]=v})
 let pos=0,d=0,left=N
 for(let t=1;t<=cap;t++){
   if(!seen[pos]){seen[pos]=1;if(!--left)return t}
   let v=state[pos];state[pos]=(v+1)&3;d=(d+(v===1?1:v===2?3:0))&3
   pos=dst[4*pos+d]
 }
 return cap+1
}
let rows=['series,k,x,y,state,visits_or_lower,censored,delay_lower'],summary=['series,k,normal,censored,minimum,median,mean_lower,maximum_lower,critical_p_upper']
function assess(id,k,m){
 const t=run(m);assert.equal(t+k,6721)
 let loss=[],cut=0
 for(let j=0;j<k;j++){
  const v=run(m,j)
  if(v>cap)cut++
  loss.push(v-t)
  rows.push([id,k,...m[j],v,+(v>cap),v-t].join(','))
 }
 loss.sort((a,b)=>a-b)
 const avg=loss.reduce((a,b)=>a+b)/k
 summary.push([id,k,t,cut,loss[0],(loss[(k-1)>>1]+loss[k>>1])/2,avg,loss[k-1],1/avg].join(','))
}
function key(m){return m.map(x=>x.join(':')).sort().join('|')}
for(let k=3;k<=160;k++){
 assess('057',k,p[k])
 if(k<160&&key(p[k])!==key(prior[k]))assess('039',k,prior[k])
 if(k%20===0)console.log(k,summary.at(-1))
}
const subsets=Array.from({length:8},(_,i)=>run(p[3].filter((_,j)=>i&(1<<j))))
console.log(p[3],subsets)
fs.writeFileSync('subsets.json',JSON.stringify({marks:p[3],visits:subsets})+'\n')
fs.writeFileSync('omissions.csv',rows.join('\n')+'\n')
fs.writeFileSync('summary.csv',summary.join('\n')+'\n')
