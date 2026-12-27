const {rows,simulate}=require('../037/paths.cjs')
const assert=require('node:assert/strict')
const table=['width,height,up_free,up_paid,best_empty_free,best_empty_paid,both_axes_paid,up_paid_vs_best_ids,both_axes_ids']
function gains(w,h){
  return rows.map(([m])=>{
    assert.equal(m.length,3)
    const [delta]=simulate(w,h,m,w*h+2*h-1)
    return delta===null?-Infinity:delta-2*Math.max(0,h-w)
  })
}
function winners(arr,cost){
  return arr.flatMap((x,i)=>x>cost?[i+1]:[])
}
function test(w,h){
  let a=gains(w,h),b=gains(h,w)
  let up=a.map(g=>g+2*Math.max(0,h-w))
  let best=a.map((g,i)=>Math.max(g,b[i]))
  const ids=winners(a,3),either=winners(best,3)
  assert(Math.max(...best)<=4)
  const row=[w,h,winners(up,0).length,winners(up,3).length,winners(a,0).length,ids.length,either.length,ids.join('|'),either.join('|')]
  table.push(row.join(','))
  if(either.join()!=='87')console.log(row.join(','))
}
for(let w=5;w<=40;w++)for(let h=5;h<=40;h++)test(w,h)
for(let n=41;n<=128;n++)test(n,n)
for(let [w,h] of [[13,268],[13,269],[13,270],[13,271],[41,81],[80,800],[127,128]]){test(w,h);test(h,w)}
require('fs').writeFileSync('winners.csv',table.join('\n')+'\n')
console.log(table.length-1,rows[86])
