"""Select targets across the public archive. Never execute code from a table."""
from pathlib import Path
import random
import relation

BASE = Path(__file__).resolve().parents[2]


def advance(book):
    tables = sorted(p.relative_to(BASE).as_posix() for p in (BASE/'experiments').glob('*/*.csv')
                    if not p.is_symlink() and p.stat().st_size<=3000000)
    seed = 72000+book['total']
    rng = random.Random(seed)
    pending = sorted(set(tables)-set(book['visited']))
    if not pending:
        book['visited']=[]
        pending = tables
    if not pending: return
    name = rng.choice(pending)
    book['visited'].append(name)
    cases = relation.discover(relation.load(BASE/name),seed)
    book['total']+=1
    book['questions']+=len(cases)
    book['confirmed']+=sum(r.get('errors')==0 for r in cases)
    book['history']=(book['history']+[dict(seed=seed,file=name,cases=cases)])[-20:]


def tick(state):
    book = state.setdefault('tables',dict(total=0,questions=0,confirmed=0,visited=[],history=[]))
    for _ in range(4):
        advance(book)


def summary(book):
    rows = ['## Q8 · 표에서 입력 열과 설명할 열을 함께 고르기','',
            f"누적 표 {book['total']}개 · 질문 {book['questions']}개 · 뒤 구간 정확 일치 {book['confirmed']}개",
            '표 안에서 발견한 관계다. 파생 열의 정의나 중복 기록일 수 있다. 원인이나 보편 공식을 확인한 결과는 아니다.','']
    for r in book['history'][-4:]:
        exact = [x for x in r['cases'] if x.get('errors')==0]
        names = ' / '.join(x['formula'] for x in exact[:2])
        rows.append('- '+r['file']+' · '+(names or '채택 보류'))
    return rows+['','']
