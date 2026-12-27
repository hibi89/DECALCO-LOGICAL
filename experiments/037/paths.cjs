const rows=require('../017-036/grid.json')[2]
function simulate(w,h,m,limit=2*w*h+500,track=false){
 const n=w*h,grid=new Uint8Array(n),seen=new Uint8Array(n)
 let x=0,y=0,d=0,left=n,v=0,u=0,repeat=0
 for(let t=1;t<=limit;t++){
  if(t===h+1)for(const [p,s] of m){
   let a=p%5,b=Math.floor(p/5)
   grid[(a<3?a:a+w-5)+(b<3?b:b+h-5)*w]=s
  }
  const i=y*w+x
  if(seen[i])repeat++
  else {seen[i]=1;if(!--left)return [n+2*h-1-t,u,v,repeat]}
  d=(d+(grid[i]===1?1:grid[i]===2?3:0))&3
  grid[i]=(grid[i]+1)&3
  if(d&1){u++;x=(x+(d===1?1:w-1))%w}
  else{v++;y=(y+(d===0?1:h-1))%h}
 }
 return [null,u,v,repeat]
}
module.exports={rows,simulate}
if(require.main===module){
 let shapes=[[5,5],[6,6],[7,7],[8,8],[9,9],[10,10],[11,11],[12,12],[13,13],[19,19],[81,81],[13,17],[17,13],[13,14],[14,13],[13,24],[13,50],[41,81],[81,41],[11,13],[12,13],[14,14],[13,12]]
 let out=shapes.map(([w,h])=>[w,h,rows.map(([m])=>simulate(w,h,m))])
 require('fs').writeFileSync('sample.json',JSON.stringify(out))
}
