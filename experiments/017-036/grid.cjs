const {solver}=require('../015/search.cjs'),fs=require('fs')
let seed=17001
function rand(n){seed=(1664525*seed+1013904223)>>>0;return Math.floor(n*seed/4294967296)}
const out={},S=solver(81,81),a=Array(81).fill(1)
function gain(m){return Math.max(-1,6722-S(a,m))}
const abc=[[80,2],[6559,2],[6560,2]]
function masks(m){return Array.from({length:8},(_,j)=>gain(m.filter((_,i)=>j>>i&1)))}
out[1]=[]
for(let i=0;i<3;i++)for(let shift of [1,-1,81,-81]){
 const m=abc.map(x=>x.slice());m[i][0]=(m[i][0]+shift+6561)%6561
 if(!m.every(([p])=>p%81)||new Set(m.map(t=>t[0])).size<3)continue
 out[1].push([i,shift,masks(m)])
}
function draw(n){
 const m=new Map()
 while(m.size<n)m.set(rand(81)*81+1+rand(80),1+rand(3))
 return [...m]
}
let small=solver(5,5),winners=[]
for(let i=1;i<25;i++)for(let j=i+1;j<25;j++)for(let k=j+1;k<25;k++){
 if(!(i%5&&j%5&&k%5))continue
 for(let u=0;u<27;u++){
 const m=[i,j,k].map((p,s)=>[p,1+Math.floor(u/3**s)%3])
 if(small([1,1,1,1,1],m)<34)winners.push(m)
 }
}
function lift(p){return p<3?p:81+p-5}
out[2]=winners.map(m=>[m,gain(m.map(([p,v])=>[81*lift(Math.floor(p/5))+lift(p%5),v])),gain(draw(3))])
function snake(b){
 let m=[]
 for(let i=0;i<b;i++){
 const p=81*(80-b+i)+(i%2?1:80)
 m.push([p,i%2?1:2],[p+81,i%2?1:2])
 }
 return m
}
out[3]=[]
for(let k=1;k<=20;k++){
 const m=k===3?abc:snake(k>>1)
 if(m.length<k)m.push([1,3])
 const gains=[gain(m),...Array.from({length:199},()=>gain(draw(k)))]
 out[3].push([k,Math.max(...gains),Math.max(...gains)-k,gains.filter(v=>v>k).length])
}
let full=snake(80)
out[4]=[]
function try4(m){out[4].push([m.length,gain(m)])}
if(gain(full)!==160)throw Error("control");try4(full)
for(let b of [1,2,4,8,16,32,64,80])for(let i=0;i<=160-b;i++){
 let m=full.filter((_,j)=>j<i||j>=i+b)
 try4(m)
 let moved=m.map(x=>x.slice()),idx=rand(m.length)
 moved[idx][0]+=moved[idx][0]%81===1?1:-1
 try4(moved)
}
function run(n,j,v,ttl,del=[],round=0){
 const grid=new Uint8Array(n*n),seen=new Set(),vis=new Uint8Array(n)
 let x=0,y=0,d=0,active=false
 for(let t=1;t<=100*n*n;t++){
  if(t===n+1&&j>=0){grid[j*n]=v;active=true}
  if(t===n+1&&round===0)for(let a of del)grid[a*n]=0
  if(active&&t===n+1+ttl){grid[j*n]=1;active=false}
  const p=y*n+x
  if(p===j*n)active=false
  if(!x&&round&&++vis[y]===round&&del.includes(y))grid[p]=0
  seen.add(p);if(seen.size===n*n)return t-(n*n+2*n-1)
  d=(d+[0,1,-1,0][grid[p]]+4)%4;grid[p]=(grid[p]+1)%4
  x=(x+[0,1,0,-1][d]+n)%n;y=(y+[1,0,-1,0][d]+n)%n
 }
 return null
}
out[5]=[1,5,20,-1].map(ttl=>[ttl,Array.from({length:81},(_,i)=>run(81,i,2,ttl))])
out[6]=[]
for(let i=0;i<13;i++)for(let j=i+1;j<13;j++){
 const f=(r)=>run(13,-1,0,0,[i,j],r)
 out[6].push([i+1,j+1,f(0),f(2),f(3)])
}
fs.writeFileSync('grid.json',JSON.stringify(out))
console.log(out[1],out[2].length,out[2].filter(r=>r[1]>0).length,out[2].filter(r=>r[2]>0).length,out[3].filter(r=>r[2]>0),out[4].length,out[4].filter(r=>r[1]==160),out[5].map(([k,d])=>[k,Math.max(...d)]),out[6].slice(0,2))

// Location-matched follow-up: unselected 5x5 layouts, same coordinate transform.
let neutral=[]
for(let i=1;i<25;i++)for(let j=i+1;j<25;j++)for(let k=j+1;k<25;k++){
 if(!(i%5&&j%5&&k%5))continue
 for(let u=0;u<27;u++){
  const m=[i,j,k].map((p,s)=>[p,1+Math.floor(u/3**s)%3])
  if(small([1,1,1,1,1],m)>=34)neutral.push(m)
 }
}
let checks=[]
for(let rep=0;rep<10;rep++){
 let hits=0,large=0
 for(let i=0;i<winners.length;i++){
   const pos=rand(neutral.length), v=neutral[pos]
   neutral[pos]=neutral.pop()
   if(gain(v.map(([p,t])=>[81*lift(Math.floor(p/5))+lift(p%5),t]))>0)hits++
   if(gain(draw(3))>0)large++
 }
 checks.push([hits,large])
}
fs.writeFileSync('transfer.json',JSON.stringify(checks));console.log(JSON.stringify(checks))
