const fs = require("node:fs");
function simulate(w,h,j,value){
  const count=w*h, grid=new Uint8Array(count),seen=new Uint8Array(count);
  const base=count+2*h-1;
  let x=0,y=0,d=0,left=count,miss=0;
  for(let t=1;t<=100*count;t++){
    if(t===h+1){
      if(grid[(j-1)*w]!==1)throw Error('unexpected initial state');
      grid[(j-1)*w]=value;
    }
    const p=y*w+x;
    if(!seen[p]){seen[p]=1;left--}
    if(t===base)miss=left;
    if(!left)return [t,t-base,miss];
    d=(d+[0,1,-1,0][grid[p]]+4)%4;
    grid[p]=(grid[p]+1)%4;
    x=(x+[0,1,0,-1][d]+w)%w;
    y=(y+[1,0,-1,0][d]+h)%h;
  }
  return ['','',miss];
}
const lines=['width,height,position,state,finish,delay,missed_at_baseline'];
for(const [w,h] of [[81,81],[4,5],[5,4],[8,8],[17,13],[13,17],[31,31]]){
  for(let j=1;j<=h;j++)for(const state of [1,0,2,3]){
    const row=simulate(w,h,j,state);
    if((state===1&&row[1]!==0)||(state===0&&row[1]!==j))throw Error('control');
    lines.push([w,h,j,state,...row].join(','));
  }
}
fs.writeFileSync('paired.csv',lines.join('\n')+'\n');
