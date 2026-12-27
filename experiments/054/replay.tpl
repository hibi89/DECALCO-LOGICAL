<!doctype html>
<html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>한 칸의 기억 · 피터 빅셀</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f3eb;color:#15332e;font:16px/1.55 system-ui,sans-serif}main{max-width:1080px;margin:auto;padding:28px clamp(14px,4vw,45px)}header,.line,.choices,.score{display:flex;align-items:center;flex-wrap:wrap;gap:9px}header,.line{justify-content:space-between}header{padding-bottom:14px;border-bottom:1px solid #b7c6bf;font-size:13px;letter-spacing:.08em;font-weight:750;color:#316158}h1{font-size:clamp(29px,5vw,48px);letter-spacing:-.055em;line-height:1.25;margin:24px 0 8px}p{margin:8px 0 15px;color:#475e58}h2{font-size:17px;margin:0}button,select{border:1px solid #9cafa6;background:#fffefa;color:inherit;font:inherit;font-size:14px;font-weight:600;padding:9px 13px;border-radius:9px;cursor:pointer;max-width:100%}button:hover{background:#e6f5e9}button:disabled{opacity:.5;cursor:default}button.active,#play{background:#16594c;color:white;border-color:#16594c}select{width:100%;margin:5px 0 14px;font-size:16px}section{border-radius:16px;margin:17px 0;padding:20px;background:white;border:1px solid #dee3db}.box{display:flex;gap:6px;flex-wrap:wrap;margin-top:9px}.box span{padding:6px 10px;border-radius:7px;background:#e8efec;font:bold 14px/1.6 ui-monospace,monospace;overflow-wrap:anywhere}.box .on{color:white;background:#166655}.box .after{color:#65756d;background:#f2f3ef}.box .marked{outline:2px solid #b47a13;outline-offset:-2px}.box .miss{background:#ffdfcb;color:#913e0b}.box .hit{background:#bcf0d6;color:#115d39}.rows{display:grid;grid-template-columns:1fr 1fr;gap:12px}.rows section{margin:0;padding:18px;min-width:0}small{color:#57726a;font-size:13px}.score{background:#102f2c;color:white;padding:20px;border-radius:14px;justify-content:space-around;gap:12px;margin-top:16px}.score div{display:grid;font-size:13px;color:#d0e5db}.score b{font-size:23px;color:#fff}.score div:last-child b{color:#93efc3}input{accent-color:#166655;max-width:100%}#step{width:100%;margin:14px 0}#explain{padding:12px 14px;border-left:3px solid #c99e49;background:#fff9e7;color:#624e2d}a{color:#1a6757}footer{font-size:13px;margin-top:20px;color:#526860}#keys{margin:10px 0}#keys button{font-family:monospace;font-size:13px;padding:6px 10px}.rows p{min-height:42px;margin-bottom:0;font-size:14px}
@media(max-width:660px){.rows{grid-template-columns:1fr}section{padding:13px}.box span{font-size:12px;padding:4px 7px}.score{justify-content:space-between;padding:14px}.score b{font-size:18px}.rows p{min-height:auto}button{padding:8px 10px}header{font-size:11px}}
</style>
<main>
<header><span>DECALCO-LOGICAL　 /　 051–054</span><span>IL LABS　·　피터 빅셀</span></header>
<h1>한 칸의 기억이 바꾼 순서</h1>
<p>문서를 읽는 순서는 같다. 보관함이 꽉 차면 왼쪽 첫 문서를 내보낸다. 읽기 전에 문서의 위치만 바꿔 보자.</p>
<label for="sample"><b>실험 선택</b></label>
<select id="sample"></select>
<div class="choices"><button id="cold">먼저 내보내기</button><button id="hot">최근 사용으로 옮기기</button><button id="reset">예시 복원</button></div>
<p id="explain"></p>
<small>표시할 문서를 고르면 위치가 바뀐다. 다시 누르면 선택을 취소한다.</small>
<div class="choices" id="keys"></div>
<section><div class="line"><h2>읽기 순서</h2><b id="where"></b></div>
<div id="requests" class="box"></div><input id="step" aria-label="읽기 단계" type="range" min="0">
<div class="choices"><button id="play">재생</button><button id="start">처음</button><button id="prev">이전</button><button id="next">다음</button><button id="end">끝까지</button></div></section>
<div class="rows"><section><div class="line"><h2>그대로 두기</h2><b id="n0"></b></div><small>오래된 순 → 최근 사용</small><div class="box" id="c0"></div><p id="m0"></p></section>
<section><div class="line"><h2>표시 후</h2><b id="n1"></b></div><small>오래된 순 → 최근 사용</small><div class="box" id="c1"></div><p id="m1"></p></section></div>
<div class="line" style="margin-top:20px"><b>끝까지 읽은 총비용</b><label>표시 한 번 = 해석 <output id="unit"></output>회　<input aria-label="표시 비용" id="cost" type="range" min="0" max="3" step=".25" value="1"></label></div>
<div class="score"><div>그대로<b id="before"></b></div><div>해석 + 표시<b id="after"></b></div><div>순이득<b id="net"></b></div></div>
<p id="state"></p>
<footer>색상은 현재 읽기 결과를 보여 준다. 주황은 새로 해석, 초록은 보관함 적중, 금색 테두리는 처음 표시한 문서다. 표준 모듈 예시는 정적 연결 목록의 일부다. 시간 측정과 실제 파일 수정은 하지 않는다. <a href="https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/054">실험 기록</a></footer>
</main>
<script>
const samples=CASES,$=id=>document.getElementById(id)
let chosen,mode,a,q,t,timer
function stop(){clearInterval(timer);timer=null;$('play').textContent='재생'}
function calc(active){
 let cache=a.slice(),states=[],count=0
 if(active)for(const x of chosen){cache.splice(cache.indexOf(x),1);if(mode==='cold')cache.unshift(x);else cache.push(x)}
 states.push({cache:cache.slice(),count,desc:'읽기 전',color:''})
 for(const x of q){
  let i=cache.indexOf(x),desc=x+' · ',color
  if(i<0){count++;desc+='새로 해석, '+cache.shift()+' 퇴출';color='miss'}
  else{cache.splice(i,1);desc+='보관함 적중';color='hit'}
  cache.push(x);states.push({cache:cache.slice(),count,desc,color})
 }
 return states
}
function chips(id,names,style){
 const target=$(id);target.replaceChildren()
 names.forEach((s,i)=>{const span=document.createElement('span');span.textContent=s;span.className=style(s,i);target.append(span)})
}
function show(n){
 t=Math.max(0,Math.min(q.length,n));$('step').value=t;$('where').textContent=t+' / '+q.length
 chips('requests',q,(_,i)=>i===t-1?'on':i>=t?'after':'')
 const runs=[calc(false),calc(true)]
 runs.forEach((run,i)=>{
  const st=run[t]
  chips('c'+i,st.cache,(x,j)=>[j===a.length-1?st.color:'',i&&chosen.includes(x)?'marked':''].join(' '))
  $('n'+i).textContent='해석 '+st.count+'회';$('m'+i).textContent=st.desc
 })
 let [b,f]=runs.map(r=>r.at(-1)),cost=+$('cost').value,charge=cost*chosen.length,net=b.count-f.count-charge
 $('unit').textContent=cost;$('before').textContent=b.count;$('after').textContent=f.count+' + '+charge;$('net').textContent=(net>0?'+':'')+net
 $('state').textContent=b.cache.join('|')===f.cache.join('|')?'마지막 보관 순서가 같아 다음 묶음은 같은 상태로 시작한다.':'마지막 보관 순서가 달라 다음 묶음의 비용도 달라질 수 있다.'
 $('prev').disabled=t===0;$('next').disabled=t===q.length
 if(t===q.length)stop()
}
function choices(){
 stop();$('keys').replaceChildren()
 for(const s of a){
  const b=document.createElement('button'),j=chosen.indexOf(s)
  b.textContent=(j<0?'':(j+1)+' · ')+s;b.className=j<0?'':'active';b.setAttribute('aria-pressed',j>=0)
  b.onclick=()=>{if(j<0)chosen.push(s);else chosen.splice(j,1);choices()}
  $('keys').append(b)
 }
 for(const m of ['hot','cold'])$(m).className=m===mode?'active':''
 show(0)
}
function load(){
 const sample=samples[+$('sample').value];a=sample.cache;q=sample.reads;chosen=sample.keys.slice();mode=sample.mode
 $('step').max=q.length;$('explain').textContent=sample.note;$('cost').value=1;choices()
}
samples.forEach((s,i)=>$('sample').add(new Option(s.name,i)))
for(const m of ['hot','cold'])$(m).onclick=()=>{mode=m;choices()}
$('sample').onchange=$('reset').onclick=load
for(const [id,fn] of Object.entries({prev:()=>t-1,next:()=>t+1,start:()=>0,end:()=>q.length}))$(id).onclick=()=>{stop();show(fn())}
$('step').oninput=e=>{stop();show(+e.target.value)}
$('cost').oninput=()=>show(t)
$('play').onclick=()=>{if(timer)return stop();if(t===q.length)show(0);$('play').textContent='멈춤';timer=setInterval(()=>show(t+1),850)}
load()
</script></html>
