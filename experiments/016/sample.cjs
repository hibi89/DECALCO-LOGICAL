const {solver}=require('../015/search.cjs'),fs=require('fs');
let seed=16016;
function random(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed*n/4294967296)}
function test(n,k,trials){
 const run=solver(n,n), base=n*n+2*n-1,a=Array(n).fill(1);
 const stats={n,k,trials:0,faster:0,equal:0,slower:0,saved:{},best:null,example:null};
 function check(m){
   const t=run(a,m);
   stats.trials++;
   if(t>base){stats.slower++;return}
   if(t===base)stats.equal++;else stats.faster++;
   stats.saved[base-t]=(stats.saved[base-t]||0)+1;
   if(stats.best===null||t<stats.best){stats.best=t;stats.example=m.map(([p,v])=>[p%n,Math.floor(p/n),v])}
 }
 if(n<=5){
  const cells=Array.from({length:n*n},(_,i)=>i).filter(i=>i%n);
  function combo(i,arr){
   if(arr.length===k){check(arr);return}
   for(let j=i;j<cells.length;j++)for(let v=1;v<=3;v++)combo(j+1,arr.concat([[cells[j],v]]))
  }
  combo(0,[])
 }else {
  for(let i=0;i<trials;i++){
   const m=new Map();
   while(m.size<k)m.set(random(n)*n+1+random(n-1),1+random(3));
   check([...m]);
  }
 }
 return stats;
}
const results=[];
for(const n of [3,4,5,81])for(const k of [2,3])results.push(test(n,k,60000));
console.log(results.filter(r=>r.n===81));
fs.writeFileSync('random.json',JSON.stringify(results,null,2)+'\n')
