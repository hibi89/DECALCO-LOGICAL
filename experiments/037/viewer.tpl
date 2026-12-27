<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>037 · 정사각형의 111개</title>
<style>body{margin:4vh auto;width:min(94%,970px);background:#101921;color:#edf1ea;font:16px/1.6 system-ui;word-break:keep-all}small{color:#85e5bd;letter-spacing:2px}h1{font-size:clamp(24px,4vw,40px);margin:8px 0}p{color:#c0ced9}main{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}section{padding:13px;background:#1a2a37;border-radius:10px}canvas{width:100%;display:block}button{font:inherit;background:#294151;color:white;border:none;border-radius:6px;padding:7px 12px;cursor:pointer;margin:3px}button.on{background:#85e5bd;color:#102124}input{width:100%;accent-color:#85e5bd}b{font-size:23px}#bar{display:flex;height:16px;gap:2px;margin-top:10px}i{display:block}strong{color:#ffd18a}@media(max-width:650px){main{display:block}canvas{width:58%;margin:auto}section{margin-bottom:8px}}</style>
<small>DECALCO-LOGICAL / 037</small><h1>왜 같은 111개가 빨라졌을까?</h1>
<p>가로 W와 세로 H를 바꾸면 142개 배치를 다시 실행합니다. 세로는 처음 출발하는 방향입니다. 성공은 기본 경로보다 한 번이라도 적게 방문하는 경우입니다.</p>
<div id=presets></div>
<label>가로 <span id=w1></span><input type=range min=10 max=30 id=w></label>
<label>세로 <span id=h1></span><input type=range min=10 max=30 id=h></label>
<b id=score></b><div id=bar></div><p id=counts></p>
<main id=maps></main>
<p>선은 실제 이동 순서입니다. <strong>주황 점</strong>은 두 번 이상 밟은 칸입니다. 주황 점을 가로로 늘어놓은 세 번째 경로에서는 가로가 길수록 다시 밟는 횟수가 늘어납니다.</p>
<label>방문 순번 <span id=num></span><input type=range min=1 id=progress></label>
<button id=go>처음부터 재생</button><button id=last>끝으로</button>
<p>원래 방향을 유지하고 너비와 높이만 교환합니다. 판 전체와 출발 방향을 함께 돌리면 같은 경로가 회전할 뿐입니다. 1번과 2번은 원자료 순서에 따른 예시입니다.</p>
<script>
const rows=__ROWS__,classes=__CLS__,$=x=>document.getElementById(x),t=$('progress'),colors=['#a8b8da','#82e6be','#6ec7ff'],names=['기본 경로','가로형 · 2번','세로형 · 1번']
let W,H,tracks,clock
function sim(m,trace=false){
 let n=W*H,b=new Uint8Array(n),seen=new Set(),x=0,y=0,d=0,path=[]
 for(let step=1;step<=n+4*(W+H);step++){
 if(step===H+1)for(let [p,s] of m){let u=p%5,v=Math.floor(p/5);b[(u<3?u:u+W-5)+(v<3?v:v+H-5)*W]=s}
 let i=y*W+x;seen.add(i);if(trace)path.push(i)
 if(seen.size===n)return trace?path:step
 d=(d+[0,1,-1,0][b[i]]+4)%4;b[i]=(b[i]+1)%4
 x=(x+[0,1,0,-1][d]+W)%W;y=(y+[1,0,-1,0][d]+H)%H
 }
 return Infinity
}
function draw(){
 let n=+t.value;$('num').textContent=n
 tracks.forEach((path,j)=>{
 const c=$('c'+j).getContext('2d'),size=560/Math.max(W,H),pt=i=>[300+((i%W)-(W-1)/2)*size,300-(Math.floor(i/W)-(H-1)/2)*size]
 c.clearRect(0,0,600,600)
 for(let i=0;i<W*H;i++){let [x,y]=pt(i);c.fillStyle='#0e1b26';c.fillRect(x-size*.46,y-size*.46,size*.92,size*.92)}
 const part=path.slice(0,n),s=new Set(),r=new Set()
 c.beginPath();c.strokeStyle=colors[j];c.lineWidth=size*.25
 let a=-900,b=-900
 for(let p of part){const [x,y]=pt(p);if(s.has(p))r.add(p);s.add(p)
 if(Math.abs(x-a)+Math.abs(y-b)>size*1.1)c.moveTo(x,y);else c.lineTo(x,y);a=x;b=y}
 c.stroke()
 for(let p of r){c.fillStyle='#ffb858';c.beginPath();c.arc(...pt(p),size*.31,0,7);c.fill()}
 c.fillStyle='white';c.beginPath();c.arc(a,b,size*.36,0,7);c.fill()
 $('d'+j).textContent='재방문 '+(part.length-s.size)+'회 · 남은 칸 '+(W*H-s.size)
 })
}
function stop(){clearInterval(clock);clock=null;$('go').textContent='처음부터 재생'}
function update(w,h){
 stop();W=w;H=h;$('w').value=w;$('h').value=h;$('w1').textContent=w;$('h1').textContent=h
 tracks=[sim([],true),sim(rows[1],true),sim(rows[0],true)]
 let base=tracks[0].length,z=[0,0,0]
 rows.forEach((m,i)=>{if(sim(m)<base)z[['R','C','?'].indexOf(classes[i])]++})
 let k=z.reduce((a,b)=>a+b);$('score').textContent=w+' × '+h+'　'+k+' / 142개 성공'
 $('counts').textContent='가로형 '+z[0]+'개 · 세로형 '+z[1]+'개 · 기타 '+z[2]+'개 · 미단축 '+(142-k)+'개'
 $('bar').innerHTML=[...z,142-k].map((v,i)=>'<i style="flex:'+v+';background:'+['#82e6be','#6ec7ff','#ffb858','#394b58'][i]+'"></i>').join('')
 $('maps').innerHTML=tracks.map((p,i)=>'<section>'+names[i]+'<br><b>'+p.length+'회</b> '+(i? (base-p.length>0?base-p.length+'회 단축':base-p.length<0?p.length-base+'회 지연':'동률'):'')+'<canvas id=c'+i+' width=600 height=600></canvas><div id=d'+i+'></div></section>').join('')
 t.max=Math.max(...tracks.map(p=>p.length));t.value=t.max;draw();return k
}
$('presets').innerHTML=[[13,13],[13,17],[17,13],[14,13],[10,30]].map(([x,y])=>'<button onclick="update('+x+','+y+')">'+x+'×'+y+'</button>').join('')
$('w').oninput=$('h').oninput=()=>update(+$('w').value,+$('h').value)
t.oninput=()=>{stop();draw()};$('last').onclick=()=>{stop();t.value=t.max;draw()}
$('go').onclick=()=>{if(clock)return stop();t.value=1;$('go').textContent='정지';clock=setInterval(()=>{t.value=Math.min(+t.max,+t.value+Math.ceil(t.max/210));draw();if(+t.value===+t.max)stop()},35)}
update(13,17)
</script></html>
