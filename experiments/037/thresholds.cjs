const {rows,simulate}=require('./paths.cjs'),{X}=require('./explore.json'),fs=require('fs')
function expected(w,h,i){
 let [m,c]=X[i-1]
 if(m==='R')return c
 if(m==='C')return c+2*(h-w)
 if(i===49)return 2*h-3*w-25
 if(i===132)return 2*h-10*w-33
 if(i===122)return 2*h-15*w-344
 return 0
}
let data=['w,h,predicted,observed,unexplained_ids'],errors=[],total=0
function test(w,h){
 let p=0,q=0,miss=[]
 for(let i=1;i<=142;i++){
  let g=expected(w,h,i),goal=g>0
  let [v]=simulate(w,h,rows[i-1][0],w*h+2*h+2*w+100)
  total++
  if(goal)p++
  if(v>0)q++
  if(goal!==(v>0)||(goal&&v!==g)){miss.push(i);errors.push([i,w,h,v,g])}
 }
 data.push([w,h,p,q,miss.join(';')].join(','))
}
for(let w of [13,16,21,31,48,67]){
 for(let [a,b] of [[3,25],[10,33],[15,344]]){
  const t=Math.floor((a*w+b)/2)
  for(let delta of [-1,0,1,2])test(w,t+delta)
 }
}
console.log(data.length-1,total,errors.length,errors.slice(0,5))
fs.writeFileSync('thresholds.csv',data.join('\n')+'\n')
