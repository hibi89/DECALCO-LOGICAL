// Search for equality in the lower bound; origin has already turned east.
// Every first visit with a useful prewrite can turn either way.
// A straight repeat or a second vertical segment in a column forces slack.
const fs=require('node:fs')
function tight(n,K){
  const count=n*n, maxTurns=2*n-3
  const info={n,K,branches:[0,0,0,0],examples:[],solutions:0,straightRepeat:0,columnAgain:0,unspent:0}
  const path=[]; function visit(p,d,state,seen,used,turns,left,columns,forced){
    info.branches[used]++
    while(true){
      const x=p%n
      if(!seen[p]){
        if(--left===0){
          if(used===K&&turns===maxTurns){info.solutions++;if(info.examples.length<10)info.examples.push(path.slice())}
          else info.unspent++
          return
        }
        if(used<K&&!forced){
          for(let val=1;val<=2;val++){
            // Branch as if val had been planted before the walk.
            path.push([x,Math.floor(p/n),val]);visit(p,d,state.slice(),seen.slice(),used+1,turns,left+1,columns.slice(),val);path.pop()
          }
        }
        state[p]=forced
        forced=0
        seen[p]=1
      }else if(state[p]===0||state[p]===3){
        info.straightRepeat++
        return
      }
      const val=state[p]
      if(val===1||val===2){
        turns++
        d=(d+(val===1?1:3))%4
        if(!(d&1)){
          if(x===0||columns[x]){info.columnAgain++;return}
          columns[x]=1
        }
      }
      state[p]=(val+1)%4
      if(d===0)p=(p+n)%count
      if(d===2)p=(p+count-n)%count
      if(d===1)p=x===n-1?p-n+1:p+1
      if(d===3)p=x===0?p+n-1:p-1
    }
  }
  let s=new Uint8Array(count),seen=new Uint8Array(count)
  for(let p=0;p<count;p+=n)s[p]=seen[p]=1
  s[0]=2
  visit(1,1,s,seen,0,0,count-n,new Uint8Array(n),0)
  return info
}
const results=[]
for(const n of [4,5,6,7,8,13,17,32,41,81]){
  const r=tight(n,3)
  console.log(n,r.solutions,r.branches,r.examples[0])
  results.push(r)
}
fs.writeFileSync('three.json',JSON.stringify(results,null,2)+'\n')
