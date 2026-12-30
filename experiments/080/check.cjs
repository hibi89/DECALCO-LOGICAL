// Exercise the offline page without network access or third-party packages.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const page=fs.readFileSync(__dirname+'/index.html','utf8')
const src=page.split('<script>')[1].split('</script>')[0]
class Element{
 constructor(){this.value=3;this.children=[];this.attr={}}
 append(x){this.children.push(x)}
 replaceChildren(){this.children=[]}
 setAttribute(k,v){this.attr[k]=v}
 removeAttribute(k){delete this.attr[k]}
 focus(){}
}
const ids={},el=id=>ids[id]??=new Element()
for(const [,id,v] of page.matchAll(/<input id="(\w+)"[^>]*value="(\d+)"/g))el(id).value=v
const app={document:{getElementById:el,createElement:()=>new Element()}}
vm.runInNewContext(src,app)
const scores=()=>['base','trial','lru'].map(k=>el(k).textContent)
assert.deepEqual(scores(),[9,8,11])
el('choices').children[1].onclick()
assert.deepEqual(scores(),[9,9,11])
el('two').onclick()
assert.deepEqual(scores(),[6,5,7])
el('path').children[2].onclick()
assert.ok(el('states').textContent.includes('A1 퇴출'))
el('none').onclick()
assert.deepEqual(scores(),[9,9,12])
let n=0
for(let c=2;c<=12;c++)for(let k=2;k<=c;k++)for(let r=0;r<=k;r++){
 assert.equal(app.run(c,k,r,0,true).reads,c+k+r+k*(c<k+r))
 for(let m=0;m<1<<k;m++){
  const j=m.toString(2).split('1').length-1
  assert.equal(app.run(c,k,r,m).reads,c+2*k-Math.max(0,j-r))
  n++
 }
}
console.log('UI events and masks',n)
