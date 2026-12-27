const fs=require('node:fs'),assert=require('node:assert/strict')
const n=6561,cap=6720
const state=new Uint8Array(n),seen=new Uint8Array(n),move=new Uint16Array(n*4)
for(let p=0;p<n;p++){
 move[4*p]=(p+81)%n;move[4*p+2]=(p+n-81)%n
 move[4*p+1]=p%81===80?p-80:p+1
 move[4*p+3]=p%81===0?p+80:p-1
}
function trial(x,y,z,a,b,c,hint){
 state.fill(0);seen.fill(0)
 if(hint)state[hint]=1
 state[x]=a;state[y]=b;state[z]=c
 let p=0,d=0,left=n
 for(let t=1;t<=cap;t++){
   if(!seen[p]){seen[p]=1;if(!--left)return true}
   if(t+left>cap)return false
   const s=state[p]
   d=(d+(s===1?1:s===2?3:0))&3;state[p]=(s+1)&3;p=move[4*p+d]
 }
 return false
}
const table=['x,tests,passed_empty,passed_singles'],pending=[]
let total=0
for(let x=1;x<=78;x++){
 let tests=0,blank=0,left=0
 for(let y=x+1;y<=79;y++)for(let z=y+1;z<=80;z++)
 for(let a=1;a<=3;a++)for(let b=1;b<=3;b++)for(let c=1;c<=3;c++){
   tests++
   if(!trial(x,y,z,a,b,c,0))continue
   blank++
   let h=1;while(h<=79&&trial(x,y,z,a,b,c,h))h++
   if(h>79){pending.push([x,y,z,a,b,c]);left++}
 }
 total+=tests
 if(x%10===0)console.log(x,total,blank,pending.length)
 table.push([x,tests,blank,left].join(','))
}
assert.equal(total,2218320)
console.log(total,pending.length)
fs.writeFileSync('counts.csv',table.join('\n')+'\n')
fs.writeFileSync('pending.json',JSON.stringify(pending)+'\n')
