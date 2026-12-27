const fs=require('node:fs'),assert=require('node:assert/strict')
const rows=fs.readFileSync('results.csv','utf8').trim().split(/\r?\n/).slice(1)
const slow={}
for(const row of rows){
 const [group,W,H,K,T,result,match]=row.split(',')
 const w=+W,h=+H,k=+K,t=+T
 const grid=new Uint8Array(w*h),seen=new Uint8Array(w*h)
 let x=0,y=0,dx=0,dy=1,left=w*h,got='timeout'
 for(let i=1;i<=2*t;i++){
   if(i===h+1)grid[k]=grid[w-1]=2
   const j=x+w*y
   if(!seen[j]){seen[j]=1;if(--left===0){got=String(i);break}}
   if(grid[j]===1)[dx,dy]=[dy,-dx]
   else if(grid[j]===2)[dx,dy]=[-dy,dx]
   grid[j]=(grid[j]+1)%4
   x=(x+dx+w)%w;y=(y+dy+h)%h
 }
 assert.equal(got,result)
 assert.equal(+(got===T),+match)
 if(got==='timeout')slow[group]=(slow[group]||0)+1
}
console.log(rows.length,slow)
