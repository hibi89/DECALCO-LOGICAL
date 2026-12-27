const fs=require("node:fs"), assert=require("node:assert/strict")
function solve(w,h,tight){
 const n=w*h,limit=n+2*w-2
 const state=new Uint8Array(n),seen=new Uint8Array(n),vertical=new Uint8Array(w)
 const move=Array.from({length:4},()=>new Int32Array(n))
 for(let p=0;p<n;p++){
  move[0][p]=(p+w)%n;move[2][p]=(p+n-w)%n
  move[1][p]=(p%w===w-1?p-w+1:p+1)
  move[3][p]=(p%w===0?p+w-1:p-1)
 }
 const marks=[],wins=[],nodes=[0,0,0,0]
 const log=[]
 function walk(p,d,t,left,forced){
  const start=log.length
  nodes[marks.length]++
  while(t+left-1+marks.length<=limit){
   const fresh=!seen[p],x=p%w
   if(fresh&&left===1){
    assert.equal(t+marks.length,limit)
    wins.push(marks.map(m=>m.join(':')).join('|'))
    break
   }
   if(forced<0&&marks.length<3&&(!tight||(fresh&&t>1))){
    for(let val=tight?1:0;val<=(tight?2:3);val++){
     if(val===state[p])continue
     marks.push([t,x,Math.floor(p/w),val])
     walk(p,d,t,left,val)
     marks.pop()
    }
   }
   const v=forced<0?state[p]:forced
   forced=-1
   const turn=v===1||v===2
   if(tight&&!fresh&&!turn)break
   d=(d+(v===1?1:v===2?3:0))&3
   let col=-1
   if(tight&&(t===1||turn)&&!(d&1)){
    if(vertical[x])break
    vertical[x]=1;col=x
   }
   log.push(p,state[p],seen[p],col)
   if(fresh){seen[p]=1;left--}
   state[p]=(v+1)&3;p=move[d][p];t++
  }
  while(log.length>start){
   const col=log.pop(),s=log.pop(),v=log.pop(),pos=log.pop()
   if(col>=0)vertical[col]=0
   seen[pos]=s;state[pos]=v
  }
 }
 walk(0,0,1,n,-1)
 return {wins:wins.sort(),nodes}
}
const table=['width,height,zero,one,two,three,three_branches,brute_branches'],details=[]
function test(w,h){
 const r=solve(w,h,true)
 let b=''
 if(w<=5&&h<=5){
  const direct=solve(w,h,false)
  assert.deepEqual(r.wins,direct.wins)
  b=direct.nodes.reduce((s,x)=>s+x,0)
 }
 const counts=[0,0,0,0]
 for(const s of r.wins)counts[s?s.split('|').length:0]++
 table.push([w,h,...counts,r.nodes[3],b].join(','))
 details.push([w,h,r.wins])
 if(w<=5&&h<=5||w>=41||h>20)console.log(w,h,counts,r.nodes[3],b,r.wins.slice(0,4))
 if(w>=5)assert.deepEqual(counts,[0,0,0,1])
}
for(let w=2;w<=16;w++)for(let h=w;h<=20;h++)test(w,h)
for(const [w,h] of [[13,268],[41,81],[81,81]])test(w,h)
fs.writeFileSync('solutions.json',JSON.stringify(details)+'\n')
fs.writeFileSync('counts.csv',table.join('\n')+'\n')
