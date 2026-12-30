"""Apply the last formula to one local case. Never alter the synthetic lineage."""
import argparse
import json
from pathlib import Path
import make_questions
import planner


def test(folder,source):
    state=make_questions.resume(folder)
    n=state['worlds']['total']
    last=make_questions.load(folder/str(n)/'operation.json')
    if not last: raise ValueError('마지막 회차에 연산이 없습니다.')
    if source.stat().st_size>3000000: raise ValueError('입력은 최대 3MB입니다.')
    data=json.loads(source.read_text(encoding='utf-8-sig'))
    result=planner.decide(data,last['winners']['reuse'])
    return dict(case=data,result=result)


def describe(payload):
    r=payload['result']
    c=r['costs']
    base=min(v for k,v in c.items() if k!='generated')
    idx=next((j for j,v in enumerate(r['order']) if r['generated_order'][j]!=v),None)
    return '\n'.join(['선택한 입력에서만 계산한 결과입니다.',
                      '실제 파일을 옮기거나 작업을 실행하지 않습니다.','',
                      f"처리한 작업  {r['processed']}개",
                      f"기준 최소  {base}회    후보  {c['generated']}회 (추가 비용 포함)",
                      f"순절감  {r['net']:+d}회",
                      '선택  '+('연구 후보' if r['chosen']=='generated' else '기존 방식')+'  ·  '+r['chosen'],
                      '선택한 순서와 후보의 첫 차이  '+(str(idx+1)+'번째' if idx is not None else '없음'),
                      '선택한 작업 번호 앞 20개  '+str(r['order'][:20]),'',
                      '기록에는 입력과 전체 순서가 포함됩니다. 개인 자료는 공유하지 마세요.'])


def save(payload,dest):
    with dest.open('x',encoding='utf8') as f: json.dump(payload,f,ensure_ascii=False)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('session',type=Path)
    p.add_argument('input',type=Path)
    p.add_argument('--record',type=Path)
    args=p.parse_args()
    payload=test(args.session,args.input)
    print(describe(payload))
    if args.record: save(payload,args.record)
