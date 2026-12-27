const {rows,simulate}=require('./paths.cjs')
let X=rows.map(([m],i)=>{
 const a=simulate(13,13,m)[0],b=simulate(13,17,m)[0]
 return a>0||b>0?[b===a?'R':'C',a]:['?',0]
})
let cases=[],extra={},bad={},sq=[];
for(let w=5;w<=48;w++)for(let h=5;h<=64;h++){
 let diff=[],hits=0
 for(let i=0;i<142;i++){
    const [mode,g]=X[i],guess=mode==='R'?g:mode==='C'?g+2*(h-w):0
    const [v]=simulate(w,h,rows[i][0],w*h+2*h+2*w+100)
    if(v>0)hits++
    if((v>0)!==(guess>0))diff.push(i+1)
    if(w>=7&&h>=7){
       if(mode==='?'&&v>0)(extra[i+1]??=[]).push([w,h,v])
       if(mode!=='?'&&v!==guess)(bad[i+1]??=[]).push([w,h,v,guess])
    }
 }
 if(w===h)sq.push([w,hits,diff])
 cases.push([w,h,hits,diff])
}
console.log('sq',sq.filter(r=>r[2].length).map(r=>[r[0],r[1],r[2].length]))
for(let [k,v] of Object.entries(extra))console.log('extra',k,v.length,v[0],v.at(-1))
for(let [k,v] of Object.entries(bad))console.log('bad',k,v.length,v[0])
require('fs').writeFileSync('explore.json',JSON.stringify({X,extra,bad,cases}))
