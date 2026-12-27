// Node.js. Separate implementation with up-positive coordinates and a flat board.
const fs = require('node:fs');
function simulate(w,h,marks){
  const n=w*h, state=new Uint8Array(n), visited=new Uint8Array(n);
  let p=0, dir=0, left=n;
  for(let step=1;step<=4*n;step++){
    if(step===h+1) for(const j of marks) state[(j-1)*w]=0;
    if(!visited[p]){
      visited[p]=1;
      if(--left===0) return step;
    }
    if(state[p]===1) dir=(dir+1)&3;
    else if(state[p]===2) dir=(dir+3)&3;
    state[p]=(state[p]+1)&3;
    switch(dir){
      case 0:p+=w;if(p>=n)p-=n;break;
      case 1:p+=p%w===w-1?1-w:1;break;
      case 2:p-=w;if(p<0)p+=n;break;
      case 3:p+=p%w===0?w-1:-1;break;
    }
  }
  throw Error('timeout');
}
const lines=['a,b,c,visits'], counts=[0,0,0,0];
const base=simulate(81,81,[]);
if(base!==6722) throw Error('baseline');
function check(m){
  const t=simulate(81,81,m);
  if(t-base!==Math.max(...m)||t-base===m.reduce((a,b)=>a+b,0)) throw Error(m.join());
  counts[m.length]++;
  lines.push([m[0],m[1],m[2]??'',t].join(','));
}
for(let a=1;a<=81;a++) for(let b=a+1;b<=81;b++){
  check([a,b]);
  for(let c=b+1;c<=81;c++)check([a,b,c]);
}
console.log(base,counts);
const data=lines.join('\n')+'\n';
console.log('raw CSV bytes',data.length);
fs.writeFileSync('runs.csv.gz',require('node:zlib').gzipSync(data,{level:9}));
