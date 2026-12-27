from pathlib import Path
import csv,json
data=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(open('summary.csv'))]
assert len(data)==155
html="""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>045 · 작업 선택 폭과 87번</title>
<style>
body{margin:0;background:#102329;color:#edf5ef;font:16px/1.6 system-ui,sans-serif}main{max-width:880px;margin:auto;padding:4vw}b,small{color:#83e4c1}h1{font-size:clamp(24px,4vw,36px);margin:8px 0}p{margin:8px 0;color:#bed0cd}svg{width:100%;display:block;background:#142e35;border-radius:10px;margin:14px 0}button{color:#e7f3f0;background:#1d4248;border:1px solid #5e898a;border-radius:6px;padding:7px 13px;font:inherit;cursor:pointer;margin:2px}input{width:100%;accent-color:#7ae0b8}section{display:flex;flex-wrap:wrap;gap:14px}article{flex:1;min-width:250px;background:#19363c;border-radius:12px;padding:16px}strong{display:block;font-size:24px}em{color:#ffb693;font-style:normal}
</style><main><small>DECALCO-LOGICAL　 /　 EXP. 045</small><h1>선택할 수 있는 작업을 줄이면?</h1>
<p>위쪽 <b>초록색</b>은 87번이 절약한 문서 해석 횟수, 아래쪽 <em>주황색</em>은 추가로 든 횟수다. 흰 선은 같은 작업을 새로 섞은 400개 순서의 평균이다.</p>
<svg viewBox="0 0 820 330" id="chart" role="img" aria-label="선택 폭에 따른 문서 해석 횟수 차이"></svg>
<label>앞에서 <b id="k"></b>개 중 선택<input id="slider" type="range" min="1" max="155" value="22"></label>
<p id="buttons"></p><section><article id="orig"></article><article id="test"></article></section>
<p>차이 = 실제 이력만 쓴 횟수 − 세 단서를 더한 횟수. 문서 4개를 보관하며 단서는 첫 세 작업에서만 사용한다. 비교 구간은 155개 선택 폭을 함께 고려한 근삿값이다.</p>
<a style="color:#83e4c1" href="https://github.com/hibi89/DECALCO-LOGICAL/tree/main/experiments/045">실험 기록과 원자료 ↗</a></main>
<script>
const rows=DATA.reverse(),el=s=>document.getElementById(s),x=k=>45+(k-1)*4.85,y=v=>167-4.6*v
let base=''
for(let i of [-30,-20,-10,0,10,20,30])base+='<path stroke="#395760" d="M40 '+y(i)+'h760"/><text x="6" y="'+(y(i)+5)+'" fill="#bed0cd">'+i+'</text>'
for(let r of rows)base+='<path stroke-width="3.6" stroke="'+(r.original_delta>0?'#7fe7bb':'#ffab82')+'" d="M'+x(r.K)+' 167V'+y(r.original_delta)+'"/>'
base+='<polyline fill="none" stroke="white" stroke-width="2" points="'+rows.map(r=>x(r.K)+','+y(r.delta)).join(' ')+'"/>'
for(let k of [1,22,50,80,110,130,155])base+='<text text-anchor="middle" x="'+x(k)+'" y="326" fill="#bed0cd">'+k+'</text>'
function show(k){
 el('slider').value=k;el('k').textContent=k
 let r=rows[k-1],d=r.original_delta
 el('chart').innerHTML=base+'<path d="M'+x(k)+' 10V304" stroke="#fdda72" stroke-width="2"/>'
 el('orig').innerHTML='원래 순서<strong>'+r.original_history+'회 → '+r.original_three+'회</strong>'+Math.abs(d)+'회 '+(d>0?'절약':d<0?'추가':'차이')
 el('test').innerHTML='새 순서 400개 평균 차이<strong>'+r.delta.toFixed(3)+'회</strong>'+r.win+'승 · '+r.tie+'무 · '+r.loss+'패<br>비교 구간 '+r.low.toFixed(2)+' ~ '+r.high.toFixed(2)
}
for(let k of [1,9,22,128,130,131,155]){let b=document.createElement('button');b.textContent=k+'개';b.onclick=()=>show(k);el('buttons').append(b)}
el('slider').oninput=e=>show(+e.target.value);show(22)
</script></html>"""
Path('view.html').write_text(html.replace('DATA',json.dumps(data,separators=(',',':'))),encoding='utf8')
