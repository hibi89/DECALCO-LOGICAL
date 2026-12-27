const {simulate,rows}=require('./paths.cjs'),{X,cases}=require('./explore.json')
let n=0,off=[],invalid=[]
for(let [w,h,z,diff] of cases){
 if(Math.min(w,h)<10||Math.max(w,h)>3*Math.min(w,h))continue
 n++
 for(let i=0;i<142;i++){
 let [mode,g]=X[i]
 const [v,u,t,r]=simulate(w,h,rows[i][0],w*h+2*(h+w)+100)
 const p=mode==='R'?g:mode==='C'?g+2*(h-w):i===48?2*h-3*w-25:0
 if((v>0)!==(p>0)||(v>0&&v!==p))invalid.push([w,h,i+1])
 if(mode!=='?'&&(v!==p||r!==2*h-1-p|| (mode==='C'?Math.abs(u-2*w)>3:Math.abs(t-2*h)>3)))off.push([w,h,i+1,v,u,t])
 }
}
console.log(n,off.length,off.slice(0,5),invalid.length)
