const rows=require('./grid.json')[2],{solver}=require('../015/search.cjs')
const results=[]
for(const [w,h] of [[33,33],[80,80],[97,97],[13,17],[17,13],[81,41],[41,81]]){
 const a=Array(h).fill(1),solve=solver(w,h),base=w*h+2*h-1
 if (solve(a)!==base)throw Error('baseline')
 const hits=rows.map(([m])=>m.map(([p,v])=>{let x=p%5,y=Math.floor(p/5);return [(y<3?y:y+h-5)*w+(x<3?x:x+w-5),v]})).map(m=>Number(solve(a,m)<base))
 console.log(w,h,hits.reduce((a,b)=>a+b));results.push([w,h,hits])
}
require('fs').writeFileSync('shapes.json',JSON.stringify(results))
