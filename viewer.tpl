<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>접힌 종이 · DECALCO-LOGICAL</title>
<style>body{background:#101820;color:#f3f1de;font:16px/1.6 system-ui;margin:4vh auto;width:min(94%,870px)}small{color:#92efc2;letter-spacing:2px}h1{margin:4px 0;font-size:clamp(26px,5vw,44px)}main{display:grid;grid-template-columns:1.35fr 1fr;gap:24px;align-items:center}canvas{width:100%;image-rendering:pixelated;border:1px solid #41525a}button,select{background:#243640;color:white;border:1px solid #49616c;padding:10px;border-radius:6px;font:inherit;cursor:pointer;margin:3px}button:hover,button.on{background:#92efc2;color:#102020}input{width:100%;accent-color:#92efc2}strong{font-size:23px}p{color:#c4d3d9;word-break:keep-all} @media(max-width:670px){main{display:block}canvas{width:min(90vw,45vh);display:block;margin:10px auto}}</style>
<small>IL LABS / DECALCO-LOGICAL &nbsp; 01—10</small><h1>같은 시간, 다른 발자국</h1>
<button id=m>001 · 겹친 지도</button><button id=u>010 · 무목적 세계</button><hr>
<main><canvas width=810 height=810 id=c></canvas><section>
<select id=s></select><p id=desc></p><strong id=stats></strong><input type=range id=t min=0><div id=num></div><button id=go>처음부터 재생</button><button id=last>끝으로</button>
<p id=legend></p></section></main>
<script>
const paths=PATHDATA, worlds=WORLDDATA,$=id=>document.getElementById(id),ctx=$('c').getContext('2d'),s=$('s'),t=$('t')
let world,timer,route
function stop(){clearInterval(timer);$('go').textContent=+t.value===+t.max?'처음부터 재생':'재생'}
function select(){
stop();t.value=t.max
if(world){
let [r,n]=worlds[s.value],b=new Uint8Array(6561),x=40,y=40,h=0;route=[]
for(let i=0;i<10000;i++){let j=y*81+x;route.push(j);h=(h+r[b[j]]+4)%4;b[j]=(b[j]+1)%4;x=(x+[0,1,0,-1][h]+81)%81;y=(y+[-1,0,1,0][h]+81)%81}
if(new Set(route).size!==n)throw Error('world')
$('desc').textContent='칸의 상태에 따라 '+r.map(v=>['좌회전','직진','우회전','뒤돌기'][v+1]).join(' → ')+'. 지나간 칸은 다음 상태가 돼. 가장자리는 반대쪽과 이어져.'
}else $('desc').textContent='파랑은 논리만, 주황은 우연만, 연두는 둘 다 밟은 곳이야. 흰 칸은 두 팀 모두 놓쳤어.'
draw();stop()}
function draw(){
let n=+t.value
ctx.fillStyle='#17232d';ctx.fillRect(0,0,810,810)
function cell(i,w,l,color){ctx.fillStyle=color;ctx.fillRect(i%w*l,Math.floor(i/w)*l,l-1,l-1)}
if(world){let counts=new Map;for(let i of route.slice(0,n))counts.set(i,(counts.get(i)||0)+1)
for(let [j,k] of counts)cell(j,81,10,['#9c81ee','#96f4cb','#ffb366','#ff7199'][k%4])
$('stats').textContent=counts.size+' / 6,561칸'
$('legend').textContent='방문 횟수에 따라 연두, 주황, 분홍, 보라가 반복돼. 15번과 17번을 비교해 봐.'
}else{let [id,c,a,b]=paths[s.value],A=new Set(a.slice(0,n+1)),B=new Set(b.slice(0,n+1))
for(let i of c)cell(i,20,40,A.has(i)?B.has(i)?'#92efc2':'#519cff':B.has(i)?'#ff954d':'#f5f2df')
$('stats').textContent='논리 '+A.size+' · 우연 '+B.size+' / '+c.length+'칸'
$('legend').textContent='논리가 놓치고 우연만 찾은 곳은 '+[...B].filter(x=>!A.has(x)).length+'칸이야.'}
$('num').textContent=n+' / '+t.max+' 걸음'}
function mode(v){world=v;t.max=v?10000:600;$('m').className=v?'':'on';$('u').className=v?'on':''
s.innerHTML=(v?worlds:paths).map((a,i)=>'<option value="'+i+'">'+(v?'세계 '+(i+1):'방 '+a[0])+'</option>').join('');s.value=v?14:31;select()}
$('m').onclick=()=>mode(false);$('u').onclick=()=>mode(true);s.onchange=select;t.oninput=()=>{stop();draw()}
$('last').onclick=select;$('go').onclick=()=>{if($('go').textContent==='정지'){stop();return}if(+t.value===+t.max)t.value=0;$('go').textContent='정지';timer=setInterval(()=>{t.value=Math.min(+t.max,+t.value+(world?40:3));draw();if(+t.value===+t.max)stop()},32)}
mode(false)
</script></html>
