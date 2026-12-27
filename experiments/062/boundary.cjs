const assert=require('node:assert/strict')
function run(base,x,value,guard){
  const a=new Uint8Array(6561),seen=new Uint8Array(6561)
  let p=0,q=0,d=0,left=6561
  for(let i=1;i<=500000;i++){
    if(i===82){
      assert.equal(p+81*q,0)
      a.fill(base,1,80)
      if(x)a[x]=value
      if(guard)a[80]=2
    }
    const j=p+81*q
    if(!seen[j]){seen[j]=1;if(!--left)return i}
    d=(d+[0,1,3,0][a[j]])%4
    a[j]=(a[j]+1)%4
    p=(p+[0,1,0,-1][d]+81)%81
    q=(q+[1,0,-1,0][d]+81)%81
  }
  throw Error('visit limit')
}
assert.equal(run(0,0,0,false),6722)
assert.equal(run(0,0,0,true),6723)
assert.equal(run(1,0,0,true),6641)
console.log('base,error,x,unguarded_visits,guarded_visits')
for(const base of [0,1])for(const v of [2,3]){
  for(let x=1;x<=79;x++){
    const a=run(base,x,v,false),c=run(base,x,v,true)
    console.log([base,v,x,a,c].join(','))
  }
}
