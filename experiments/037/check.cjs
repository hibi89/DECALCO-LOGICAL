const {rows,simulate}=require('./paths.cjs'),{X}=require('./explore.json')
const fs=require('fs')
const set=new Set()
for(let n=7;n<=128;n++)set.add([n,n].join())
for(let w of [10,11,13,17,24,29,41,50,61,80,81,97,113,127]){
 for(let h of [10,11,w-2,w-1,w+1,w+2,Math.floor((3*w+25)/2),Math.floor((3*w+25)/2)+1,3*w,5*w,10*w])if(h>=10)set.add([w,h].join())
}
let lines=['width,height,success,rows,columns,extra,exceptions'],exception={},wrong=[]
const catalog=['id,class,square_gain,horizontal_moves_13x17,vertical_moves_13x17,revisits_13x17']
for(let i=0;i<142;i++){
 let [m,c]=X[i],z=simulate(13,17,rows[i][0])
 catalog.push([i+1,m,m=='?'?'':c,...(z[0]===null?['','','']:z.slice(1))].join(','))
}
for(let s of set){
 const [w,h]=s.split(',').map(Number)
 let a=0,b=0,other=[]
 for(let i=0;i<142;i++){
   const [m,c]=X[i], [v,x,y,dup]=simulate(w,h,rows[i][0],w*h+2*(w+h)+50)
   if(m!=='?'){
      if(v!==c+(m==='C'?2*(h-w):0))wrong.push([w,h,i+1,v])
      if(v>0){if(m==='C')b++;else a++}
   }else if(v>0){
      other.push(i+1)
      if(i!==48)(exception[i+1]??=[]).push([w,h,v])
   }
   if(i===48&&w>=10&&h>=10&&((v>0)!==(2*h-3*w-25>0)))wrong.push([w,h,i+1,v])
 }
 lines.push([w,h,a+b+other.length,a,b,other.length,other.join(';')].join(','))
}
console.log(set.size,wrong.length,wrong.slice(0,3),Object.entries(exception).map(([id,v])=>[id,v.length,v[0]]))
fs.writeFileSync('checks.csv',lines.join('\n')+'\n')
fs.writeFileSync('catalog.csv',catalog.join('\n')+'\n')
