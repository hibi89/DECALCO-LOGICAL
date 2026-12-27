const fs=require('node:fs'),assert=require('node:assert/strict')
const n=6561,cap=6721
const state=new Uint8Array(n),seen=new Uint8Array(n),move=new Uint16Array(n*4)
for(let p=0;p<n;p++){
 move[4*p]=(p+81)%n;move[4*p+2]=(p+n-81)%n
 move[4*p+1]=p%81===80?p-80:p+1
 move[4*p+3]=p%81===0?p+80:p-1
}
function trial(m,keep){
 const [x,y,a,b]=m
 state.fill(0);seen.fill(0)
 for(const j of keep)state[j]=1
 state[x]=a;state[y]=b
 let p=0,d=0,left=n
 for(let t=1;t<=cap;t++){
   if(!seen[p]){seen[p]=1;if(!--left)return t}
   if(t+left>cap)return t+left
   const z=state[p]
   d=(d+(z===1?1:z===2?3:0))&3;state[p]=(z+1)&3;p=move[4*p+d]
 }
 return cap+1
}
let pending=[]
for(let x=1;x<=79;x++)for(let y=x+1;y<=80;y++)for(let a=0;a<=3;a++)for(let b=0;b<=3;b++)pending.push([x,y,a,b])
const results=['x,y,state_x,state_y,kept,lower_bound']
function run(keep){
 pending=pending.filter(m=>{
   const t=trial(m,keep)
   if(t<=cap)return true
   results.push([...m,keep.join('|'),t].join(','))
   return false
 })
}
const all=Array.from({length:79},(_,i)=>i+1)
run([]);console.log('empty',pending.length)
for(let x of all)run([x])
console.log('one',pending.length)
run(all)
console.log('all',pending.length)
for(let i=1;i<=78&&pending.length;i++)for(let j=i+1;j<=79;j++)run([i,j])
console.log('two',pending.length)
if(pending.length)for(let x of all)run(all.filter(i=>i!==x))
let seed=63087
for(let j=0;j<2000&&pending.length;j++)run(all.filter(()=>{seed=(1664525*seed+1013904223)>>>0;return seed<2147483648}))
console.log('final',pending.length,pending.slice(0,8))
assert.equal(pending.length+results.length-1,50560)
fs.writeFileSync('counterexamples.csv',results.join('\n')+'\n')
fs.writeFileSync('pending.json',JSON.stringify(pending)+'\n')
