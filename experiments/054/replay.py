from pathlib import Path
import json,csv
from optimize import sim
cases=[dict(name='01　하나로 일곱 번 절약하기',cache=list('ABCDEFGH'),reads=list('XABCDEFG'),keys=['H'],mode='cold',note='예시에서 H는 이번에 쓰지 않는다. H가 먼저 나가면 나머지 일곱 문서가 모두 살아남는다.'),
       dict(name='02　맞는 기억 때문에 손해 보기',cache=list('ABCD'),reads=list('XBCA'),keys=['A'],mode='hot',note='예시의 A는 분명히 필요한 문서다. 그런데 A를 보호하면 먼저 쓸 B와 C가 차례로 밀려난다.')]
seq=[k for pair in list(csv.reader(open('../049/edges.csv',encoding='utf8')))[1:] for k in pair]
for row in csv.DictReader(open('decisions.csv',encoding='utf8')):
    if row['method']!='best':continue
    c,i,j=map(int,[row['C'],row['start'],row['end']])
    cache=sim([],seq[:i-1],cap=c)[1]
    cases.append(dict(name=f'{len(cases)+1:02}　표준 모듈 {c}칸 · {i}~{j}번째 읽기',cache=cache,reads=seq[i-1:j],keys=row['demote'].split('|'),mode='cold',note=f"054의 예시에서 해석 {row['reads_saved']}회를 아꼈다. 금색 테두리 문서를 직접 바꿔 결과를 비교할 수 있다."))
Path('replay.html').write_text(Path('replay.tpl').read_text(encoding='utf8').replace('CASES',json.dumps(cases,ensure_ascii=False)),encoding='utf8')
