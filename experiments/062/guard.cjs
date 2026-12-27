const fs=require('node:fs'), assert=require('node:assert/strict')
function* subset(w,k,start=1,a=[]){
 if(k===0){yield a;return}
 for(let x=start;x<w-1;x++)yield* subset(w,k-1,x+1,[...a,x])
}
const summary=['n,threshold,kept,sets,before,remaining,simulations']
const failures=['n,x,y,value,example_kept,lower_bound']
const winners=['n,x,y,value,maximum_on_tests,cases']
function test(n){
 const N=n*n,bound=N+2*n,maxk=n===81?3:n-2
 const seen=new Uint8Array(N),state=new Uint8Array(N),move=new Uint32Array(N*4)
 for(let p=0;p<N;p++){
   move[4*p]=(p+n)%N;move[4*p+2]=(p+N-n)%N
   move[4*p+1]=p%n===n-1?p-n+1:p+1
   move[4*p+3]=p%n===0?p+n-1:p-1
 }
 function trial(g,keep){
    state.fill(0);seen.fill(0)
    for(let p=0;p<N;p+=n)state[p]=seen[p]=1
    for(let x of keep)state[x]=1
    if(g.v>=0)state[g.y*n+g.x]=g.v
    let p=0,d=0,left=N-n
    for(let t=n+1;t<=bound;t++){
       if(!seen[p]){seen[p]=1;if(--left===0)return t}
       if(t+left>bound)return t+left
       const v=state[p];state[p]=(v+1)&3
       d=(d+(v===1?1:v===2?3:0))&3;p=move[p*4+d]
    }
    return bound+1
 }
 let candidates=[{x:-1,y:-1,v:-1,worst:0}]
 for(let y=0;y<n;y++)for(let x=1;x<n;x++)for(let v=0;v<4;v++)candidates.push({x,y,v,worst:0})
 let sets=0
 for(let k=0;k<=maxk;k++){
   const before=candidates.length
   let cases=0,sims=0
   for(const keep of subset(n,k)){
     cases++;sets++
     candidates=candidates.filter(g=>{
       const t=trial(g,keep);sims++
       if(t>bound){
         failures.push([n,g.x,g.y,g.v,keep.join('|'),t].join(','))
         return false
       }
       g.worst=Math.max(g.worst,t)
       return true
     })
   }
   summary.push([n,bound,k,cases,before,candidates.length,sims].join(','))
 }
 for(const g of candidates)winners.push([n,g.x,g.y,g.v,g.worst,sets].join(','))
 assert(candidates.some(g=>g.x===n-1&&g.y===0&&g.v===2))
 console.log(n,candidates.length,candidates.slice(0,6))
}
for(let n=5;n<=12;n++)test(n)
test(81)
for(let [file,data] of Object.entries({summary,failures,winners}))fs.writeFileSync(file+'.csv',data.join('\n')+'\n')
