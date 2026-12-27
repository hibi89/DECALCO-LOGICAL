const {solver}=require('../015/search.cjs')
const {simulate,rows}=require('../037/paths.cjs')
const fs=require('node:fs'),assert=require('node:assert/strict')
const key=m=>m.map(z=>z.join(':')).sort().join('|')
function full(w,h){
  const judge=solver(w,h),initial=Array(h).fill(1)
  const cells=Array.from({length:w*h},(_,i)=>i).filter(i=>i%w)
  let tests=0,wins=[]
  for(let i=0;i<cells.length;i++)for(let j=0;j<i;j++)for(let k=0;k<j;k++)
    for(let a=1;a<=3;a++)for(let b=1;b<=3;b++)for(let c=1;c<=3;c++){
      const m=[[cells[i],a],[cells[j],b],[cells[k],c]]
      tests++
      const t=judge(initial,m)
      if(t+3<w*h+2*w-1){
        assert.equal(t,w*h+2*w-5)
        wins.push(key(m.map(([p,v])=>[p%w,Math.floor(p/w),v])))
      }
    }
  return {tests,wins:wins.sort()}
}

// Branch on fresh visits, without fixing the order or locations of the marks.
// Roll back each branch in place, recording the previous state and column flags.
function tight(w,h){
 const cells=new Uint8Array(w*h),seen=new Uint8Array(w*h),col=new Uint8Array(w)
 for(let i=0;i<w*h;i+=w)cells[i]=seen[i]=1
 cells[0]=2;col[0]=1
 const path=[],wins=[],log=[],branches=[0,0,0,0]
 function walk(p,d,left,value){
   const base=log.length
   branches[path.length]++
   while(true){
     const x=p%w
     if(!seen[p]){
       if(left===1){
         assert.equal(path.length,3)
         wins.push(key(path));break
       }
       if(!value&&path.length<3)for(let s=1;s<=2;s++){
         path.push([x,Math.floor(p/w),s])
         walk(p,d,left,s)
         path.pop()
       }
       left--
     }else if(cells[p]===0||cells[p]===3)break
     const v=seen[p]?cells[p]:value
     value=0
     let flag=-1
     if(v===1||v===2){
       d=(d+(v===1?1:3))%4
       if(d%2===0){
         if(col[x])break
         col[x]=1;flag=x
       }
     }
     log.push(p,cells[p],seen[p],flag)
     cells[p]=(v+1)%4;seen[p]=1
     if(d===0)p=(p+w)%(w*h)
     else if(d===2)p=(p+w*h-w)%(w*h)
     else if(d===1)p+=x===w-1?1-w:1
     else p+=x===0?w-1:-1
   }
   while(log.length>base){
     let f=log.pop(),s=log.pop(),v=log.pop(),i=log.pop()
     if(f>=0)col[f]=0
     seen[i]=s;cells[i]=v
   }
 }
 walk(1,1,w*h-h,0)
 return {branches,wins:wins.sort()}
}
const out=['width,height,exhaustive_trials,three_mark_branches,winners,placements']
let total=0
function test(w,h,brute){
 const result=tight(w,h),exact=brute?full(w,h):null
 if(exact){assert.deepEqual(result.wins,exact.wins);total+=exact.tests}
 assert.equal(result.wins.length,w===4?4:1)
 assert(result.wins.includes(key([[w-1,0,2],[w-1,h-1,2],[w-2,h-1,2]])))
 out.push([w,h,exact?.tests??'',result.branches[3],result.wins.length,result.wins.join(' ')].join(','))
}
for(let w=4;w<=16;w++)for(let h=w;h<=25;h++)test(w,h,w<=7&&h<=9)
for(let [w,h] of [[4,81],[5,81],[13,268],[17,36],[41,81],[81,81]])test(w,h,false)
fs.writeFileSync('shapes.csv',out.join('\n')+'\n')
console.log(total,out.length-1)
const stats=['w,h,net_before_cost,number,ids']
for(let [w,h] of [[13,13],[13,17],[41,81],[81,81]]){
 const group={}
 rows.forEach(([m],i)=>{
   const gain=(x,y)=>(simulate(x,y,m,x*y+2*y-1)[0]??-Infinity)-2*(y-w)
   const g=Math.max(gain(w,h),gain(h,w))
   const label=g>0?g:'nonpositive'
   ;(group[label]??=[]).push(i+1)
 })
 for(let [k,v] of Object.entries(group))stats.push([w,h,k,v.length,v.join('|')].join(','))
}
fs.writeFileSync('cost.csv',stats.join('\n')+'\n')
console.log(stats.map(x=>x.split(',').slice(0,4)))
