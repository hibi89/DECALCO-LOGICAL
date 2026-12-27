const assert=require('node:assert/strict')
let seed=20261227
function rand(n){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0
  return Math.floor(n*seed/4294967296)
}
function visit(w,h,row,limit){
  const a=new Uint8Array(w*h),seen=new Uint8Array(w*h)
  let x=0,y=0,dx=0,dy=1,left=w*h
  for(let i=1;i<=limit;i++){
    if(i===h+1){assert.equal(x+w*y,0);a.set(row,1);a[w-1]=2}
    const j=x+w*y
    if(!seen[j]){seen[j]=1;if(!--left)return i}
    if(a[j]===1)[dx,dy]=[dy,-dx]
    else if(a[j]===2)[dx,dy]=[-dy,dx]
    a[j]=(a[j]+1)%4
    x=(x+dx+w)%w;y=(y+dy+h)%h
  }
  return null
}
function predict(w,h,row){
  const t=w*h+w-1
  if(row.includes(3))return t+w+4+row.lastIndexOf(3)
  return row.includes(0)?t+4+row.lastIndexOf(0):t
}
console.log('W,H,mode,binary,one3,multiple3,mismatch,replace_rightmost3_with2,miss_with2')
for(const [w,h] of [[3,2],[5,2],[7,3],[9,11],[11,5],[13,37],[37,13],[81,81],[96,17]]){
  const all=w<=11,n=all?3**(w-2):512
  let counts=[0,0,0],fail=0,tests=0,miss=0
  for(let k=0;k<n;k++){
    const row=Array.from({length:w-2},(_,j)=>[0,1,3][all?Math.floor(k/3**j)%3:rand(3)])
    const c=row.filter(v=>v===3).length
    counts[Math.min(2,c)]++
    const t=predict(w,h,row)
    if(visit(w,h,row,t)!==t)fail++
    if(c){
      tests++;row[row.lastIndexOf(3)]=2
      if(visit(w,h,row,t)!==t)miss++
    }
  }
  console.log([w,h,all?'all':'sample',...counts,fail,tests,miss].join(','))
}
