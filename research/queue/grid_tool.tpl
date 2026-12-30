<!doctype html>
<html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>데칼코 로지컬 · 격자 예측과 검산</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:990px;padding:28px 5%;font:16px/1.7 system-ui;color:#172b2d;background:#f2f2eb;word-break:keep-all}
header{display:flex;justify-content:space-between;flex-wrap:wrap;font:700 13px monospace;letter-spacing:.1em;border-bottom:2px solid;padding:12px 0}
h1{font-size:clamp(26px,4vw,40px);letter-spacing:-.05em;margin:20px 0 0}p{margin:6px 0 18px}section{border-radius:16px;background:white;padding:20px;margin:16px 0}
.controls,.facts,nav{display:flex;gap:12px;flex-wrap:wrap;align-items:end}label,.facts>div{flex:1 1 120px}
input,button{font:inherit;color:inherit;border:1px solid #b1bfba;padding:8px 12px;border-radius:8px;background:white}input{width:100%;display:block}button{font-weight:650;cursor:pointer}button:hover{background:#d5f0df}
#go{background:#0c6753;color:white}.facts{background:#153c38;color:#ddf1e9}b{display:block;color:#c7f9d2;font-size:26px}
#status{font-weight:bold;margin:0;width:100%}canvas{display:block;width:100%;max-height:370px;background:#f5f7f4;border-radius:8px;margin:14px 0}
small{color:#506461}#formula{font:600 17px/1.7 monospace;overflow-wrap:anywhere}#error{color:#942b14}
</style>
<body>
<header><span>DECALCO–LOGICAL</span><span>072 / GRID</span></header>
<h1>표시 하나를 옮기면 얼마나 달라질까?</h1>
<p>위로 한 바퀴 돈 뒤 바닥 두 곳에 좌회전 표시를 남깁니다. 숫자 표에서 찾은 예측과 실제 격자 탐색을 비교해 보세요.</p>
<section>
<nav><button id="inside">조건 안</button><button id="outside">한 칸 바깥</button><button id="short">낮은 격자</button></nav>
<div class="controls">
<label>너비 w<input type="number" min="10" max="120" id="w" value="23"></label>
<label>높이 h<input type="number" min="5" max="120" id="h" value="17"></label>
<label>표시 위치 k<input type="number" min="1" id="k" value="11"></label>
<button id="go">검산하기</button></div>
<div id="error" role="alert"></div></section>
<section class="facts" aria-live="polite">
<div>예측 방문 수<b id="guess"></b></div><div>모의실험 방문 수<b id="actual"></b></div><div>방문한 칸<b id="seen"></b></div>
<p id="status"></p></section>
<section><div id="formula"></div><div id="guard"></div>
<canvas width="840" height="350" id="map"></canvas>
<small>원점은 왼쪽 아래입니다. 주황색은 표시한 두 칸, 짙은 초록은 방문 횟수가 많은 칸입니다. 빨간 테두리는 마지막 칸입니다.</small></section>
<p>067번의 96행에서 복원한 066번 가설입니다. 066번 관측값에서 예측을 보류할 조건을 찾았습니다. 두 표에 없던 크기에서 예측한 307건은 일치했고, 조건 밖 462건과 탐색 한도 도달 3건은 예측하지 않았습니다.</p>
<small>모든 크기에 대한 수학적 증명은 없습니다. 모의실험 한도는 칸 수의 12배입니다. 입력 가능한 너비는 10~120, 높이는 5~120, k는 1~너비−2입니다. 이 파일은 오프라인에서 계산합니다.</small>
<script id="model" type="application/json">__MODEL__</script>
<script>
const get=id=>document.getElementById(id),model=JSON.parse(get('model').textContent);
const put=(id,v)=>get(id).textContent=v;
put('formula','예측 = '+model.bias+model.terms.map(([c,n])=>(c<0?' − ':' + ')+(Math.abs(c)===1?'':Math.abs(c)+'×')+n.join('×')).join(''));
put('guard','허용 조건   '+model.guard.map(([a,v])=>a.join(' − ')+' ≥ '+v).join('   ·   '));
const canvas=get('map'),ctx=canvas.getContext('2d');
function run(){
 const [w,h,k]=['w','h','k'].map(x=>get(x).valueAsNumber),row={w,h,k};
 get('k').max=w-2;
 if(![w,h,k].every(Number.isInteger)||w<10||w>120||h<5||h>120||k<1||k>w-2){
   put('error','입력 범위를 확인하세요. k는 1부터 너비보다 2 작은 값까지입니다.');
   for(const id of ['guess','actual','seen','status'])put(id,'—');
   ctx.clearRect(0,0,840,350);return
 }
 put('error','');
 const admitted=model.guard.every(([[a,b],low])=>row[a]-(b?row[b]:0)>=low);
 const forecast=model.terms.reduce((sum,[c,names])=>sum+names.reduce((v,key)=>v*row[key],c),model.bias);
 const n=w*h,cells=new Uint8Array(n),hits=new Uint32Array(n);
 let x=0,y=0,d=0,count=0,t=0,last;
 while(t<12*n&&count<n){
   if(t===h)cells[k]=cells[w-1]=2;
   last=x+w*y;
   if(hits[last]++===0)count++;
   d=(d+[0,1,3,0][cells[last]])%4;cells[last]=(cells[last]+1)%4;
   x=(x+[0,1,0,-1][d]+w)%w;y=(y+[1,0,-1,0][d]+h)%h;t++;
 }
 put('guess',admitted?forecast:'보류');put('actual',count<n?'한도 도달':t);put('seen',count+' / '+n);
 put('status',!admitted?'조건 밖이라 예측을 보류했습니다.':count<n?'탐색을 마치지 못했습니다.':forecast===t?'예측과 모의실험이 일치합니다.':'새 반례입니다. 이 조건에서는 예측을 쓰지 마세요.');
 ctx.clearRect(0,0,840,350);
 let s=Math.min(820/w,330/h),x0=(840-s*w)/2,y0=(350-s*h)/2;
 for(let i=0;i<n;i++){
   const u=x0+(i%w)*s,v=y0+(h-1-Math.floor(i/w))*s;
   ctx.fillStyle=i===k||i===w-1?'#e4923b':hits[i]===0?'#d3d6d3':hits[i]===1?'#b5ddca':hits[i]===2?'#62ac90':'#15634e';
   ctx.fillRect(u,v,s-.55,s-.55);
   if(i===last){ctx.strokeStyle='#ac3723';ctx.lineWidth=2;ctx.strokeRect(u,v,s,s)}
 }
}
function example(w,h,k){get('w').value=w;get('h').value=h;get('k').value=k;run()}
get('inside').onclick=()=>example(19,15,11);get('outside').onclick=()=>example(19,15,12);
get('short').onclick=()=>example(23,14,11);get('go').onclick=run;
for(let id of ['w','h','k'])get(id).oninput=run;
run();
</script></body></html>
