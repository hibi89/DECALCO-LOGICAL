const fs=require('node:fs'),assert=require('node:assert/strict')
const data=fs.readFileSync('failures.csv','utf8').trim().split(/\r?\n/).slice(1)
const witnesses=new Set()
let count=0
for(const row of data){
 let [n,x,y,v,hint,lb]=row.split(',')
 if(n!=='81')continue
 assert(['','1','2'].includes(hint))
 x=Number(x);y=Number(y);v=Number(v)
 assert((x===-1&&y===-1&&v===-1)||(x>0&&x<81&&y>=0&&y<81&&v>=0&&v<=3))
 const id=[x,y,v].join(':')
 assert(!witnesses.has(id));witnesses.add(id)
 const a=new Uint8Array(6561),seen=new Uint8Array(6561)
 // Separate full replay, starting from the first visit rather than the return.
 let px=0,py=0,dx=0,dy=1,left=6561
 for(let i=1;i<=6723;i++){
   if(i===82){
      if(hint)a[Number(hint)]=1
      if(x>0)a[81*y+x]=v
   }
   const pos=px+81*py
   if(!seen[pos]){seen[pos]=1;left--}
   const z=a[pos]
   if(z===1){const save=dx;dx=dy;dy=-save}
   if(z===2){const save=dx;dx=-dy;dy=save}
   a[pos]=(z+1)%4
   px=(px+dx+81)%81;py=(py+dy+81)%81
 }
 assert(left>0,id)
 count++
}
assert.equal(count,25920);assert(!witnesses.has('80:0:2'))
console.log(count,'distinct failures independently replayed')
