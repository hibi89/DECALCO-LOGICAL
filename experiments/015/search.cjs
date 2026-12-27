const fs=require('fs');
// After the initial H visits, positive y follows the original heading.
// A run stops as soon as it cannot finish by the baseline deadline.
function solver(w,h){
 const n=w*h, end=n+2*h-1, state=new Uint8Array(n),seen=new Uint8Array(n);
 const next=Array.from({length:4},()=>new Uint32Array(n));
 for(let p=0;p<n;p++){
   next[0][p]=(p+w)%n;next[2][p]=(p+n-w)%n;
   next[1][p]=p%w===w-1?p-w+1:p+1;
   next[3][p]=p%w===0?p+w-1:p-1;
 }
 return function(a,extra=[]){
   state.fill(0);seen.fill(0);
   for(let i=0;i<h;i++){state[i*w]=a[i];seen[i*w]=1}
   for(const [p,v] of extra)state[p]=v;
   let p=0,d=0,left=n-h;
   for(let t=h+1;t<=end;t++){
     if(!seen[p]){seen[p]=1;if(--left===0)return t}
     if(t+left>end)return Infinity;
     const v=state[p];
     d=(d+(v===1?1:v===2?3:0))&3;
     state[p]=(v+1)&3;p=next[d][p];
   }
   return Infinity;
 }
}
function sweep(w,h,limit){
 const solve=solver(w,h),a=Array(h).fill(1),base=w*h+2*h-1;
 const rows=Array.from({length:limit+1},(_,k)=>({w,h,k,total:0,faster:0,equal:0,slower:0,best:Infinity,pattern:''}));
 function walk(start,k){
    const v=solve(a),r=rows[k];r.total++;
    if(v<base)r.faster++;else if(v===base)r.equal++;else r.slower++;
    if(v<r.best){r.best=v;r.pattern=a.join('')}
    if(k===limit)return;
    for(let i=start;i<h;i++){
      for(let val=2;val<=3;val++){a[i]=val;walk(i+1,k+1)}
      a[i]=1;
    }
 }
 walk(0,0);
 return rows;
}
module.exports={solver,sweep};
if(require.main===module){
 let rows=[];
 for(let h=2;h<=10;h++)for(let w=2;w<=16;w++)rows.push(...sweep(w,h,h));
 for(const [w,h] of [[13,17],[17,13],[31,31],[81,81]])rows.push(...sweep(w,h,3));
 fs.writeFileSync('first.csv',[Object.keys(rows[0]).join(','),...rows.map(r=>Object.values(r).join(','))].join('\n').replaceAll('Infinity','')+'\n');
 console.log(rows.filter(r=>r.w===81||r.h===17||r.w===4&&r.h===5));
 console.log(rows.filter(r=>r.k>=2&&r.faster).slice(-4));
}
