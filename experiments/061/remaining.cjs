const fs=require('node:fs'),assert=require('node:assert/strict')
const n=6561,w=81,base=6722
const seen=new Uint8Array(n),state=new Uint8Array(n),next=new Uint32Array(4*n)
for(let i=0;i<n;i++){
 next[i*4]=(i+w)%n;next[i*4+1]=(i%w===w-1?i-w+1:i+1)
 next[i*4+2]=(i+n-w)%n;next[i*4+3]=(i%w===0?i+w-1:i-1)
}
function simulate(keep,safe){
 seen.fill(0);state.fill(0)
 for(const x of keep)state[x]=1
 if(safe)state[80]=2
 let p=0,d=0,left=n
 for(let t=1;t<=2000000;t++){
  if(!seen[p]){seen[p]=1;if(!--left)return t-base}
  let s=state[p];d=(d+(s===1?1:s===2?3:0))&3;state[p]=(s+1)&3
  p=next[4*p+d]
 }
 return 2000001-base
}
function* few(start,n,a=[]){
 if(!n){yield a;return}
 for(let i=start;i<=79;i++)yield* few(i+1,n-1,[...a,i])
}
const rows=['kept,without,with_end'],stats=['count,end,trials,faster,tie,slower,cut,min,median,mean_lower,worst_lower,worst_kept']
for(let k=0;k<=3;k++){
 const series=[[],[]]
 for(const a of few(1,k)){
  const d=simulate(a,false),e=simulate(a,true)
  let m=79;while(a.includes(m))m--
  assert.equal(e,m+3-81)
  rows.push([a.join('|'),d,e].join(','))
  series[0].push([d,a]);series[1].push([e,a])
 }
 series.forEach((s,j)=>{
  s.sort((a,b)=>a[0]-b[0]);const t=s.length
  const ds=s.map(a=>a[0])
  stats.push([k,j,t,ds.filter(x=>x<0).length,ds.filter(x=>x===0).length,ds.filter(x=>x>0).length,
   ds.filter(x=>x+base>2000000).length,ds[0],(ds[(t-1)>>1]+ds[t>>1])/2,ds.reduce((a,b)=>a+b)/t,ds.at(-1),s.at(-1)[1].join('|')].join(','))
  console.log(stats.at(-1))
 })
}
fs.writeFileSync('remaining.csv',rows.join('\n')+'\n')
fs.writeFileSync('stats.csv',stats.join('\n')+'\n')
