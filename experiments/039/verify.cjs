// Reuse the earlier independent simulator. It rejects paths slower than baseline.
const {solver}=require('../015/search.cjs')
const assert=require('node:assert/strict'),fs=require('node:fs');
const marks=require('./marks.json')
const base=6722,a=Array(81).fill(1),solve=solver(81,81)
for(let k=0;k<160;k++){
 const parts=marks[k].map(([x,y,v])=>[x+81*y,v])
 assert.equal(k,new Set(parts.map(z=>z[0])).size)
 assert.equal(solve(a,parts),k<2?base:k===2?6720:6721-k)
}
const result=[]
for(let n of [3,4,5,6,81]){
 const judge=solver(n,n),col=Array(n).fill(1),normal=n*n+2*n-1
 let options=[]
 for(let i=1;i<n*n;i++)if(i%n)for(let v=1;v<=3;v++)options.push([i,v])
 for(const k of n===81?[1]:[1,2]){
   let tests=0,best=Infinity,ways=0
   function record(t){
     tests++
     if(t<best){best=t;ways=1}
     else if(t===best)ways++
   }
   for(let i=0;i<options.length;i++){
    if(k===1)record(judge(col,[options[i]]))
    else for(let j=0;j<i;j++)if(options[i][0]!==options[j][0])record(judge(col,[options[i],options[j]]))
   }
   result.push({n,k,tests,best,ways})
   let tight=require('./small-budget.json').find(r=>r.n===n&&r.K===k)
   if(tight)assert.equal(tight.solutions,best===normal-1-k?ways:0)
 }
}
console.log(result)
assert.equal(result.at(-1).best,base)
fs.writeFileSync('brute.json',JSON.stringify(result,null,2)+'\n')
