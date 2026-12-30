"""Apply Q8's inferred relations to a full table, including held-out bytes."""
import lzma
import relation
import tablecodec
import tables


def assess(path,seed):
    raw=path.read_bytes()
    try:
        sep,end,header,cols=tablecodec.columns(raw)
    except ValueError:
        return dict(reason='literal')
    n=len(cols[0])//2
    if n<36: return dict(reason='short')
    data={k:v[:n] for k,v in relation.load(path).items()}
    reports=relation.discover(data,seed)
    models=[r['model'] for r in reports if r.get('errors')==0]
    # Retain the exact original line endings, header, empty cells and exceptions.
    lines=raw.split(sep)
    evaluation=sep.join([lines[0]]+lines[n+1:])
    compressed,stats=tablecodec.pack(evaluation,models)
    if tablecodec.decode(compressed)!=evaluation: raise ValueError('byte mismatch')
    reference=len(lzma.compress(evaluation))
    return dict(train_rows=min(n,relation.LIMIT),test_rows=len(cols[0])-n,models=models,
                results=stats,xz=reference,passed=stats['saved']>0 and
                stats['stored']<min(reference,stats['plain_zlib']))


def tick(state):
    book=state.setdefault('codec',dict(total=0,history=[],passed=0))
    for q in state['tables']['history'][-4:]:
        entry=assess(tables.BASE/q['file'],q['seed'])
        entry.update(file=q['file'],seed=q['seed'],run=state['evolution']['run'])
        book['total']+=1
        book['passed']+=int(entry.get('passed',False))
        book['history']=(book['history']+[entry])[-20:]


def release(book,dest):
    candidates=[x for x in book['history'] if x.get('passed')]
    if candidates:
        tablecodec.export(candidates[-1]['models'],dest/'table_candidate.py')


def summary(book):
    rows=['## Q9 · 식을 활용한 CSV 원본 복원','',
          f"누적 {book['total']}회 중 {book['passed']}회 크기 비교 통과. 기준은 원본 zlib, 열 단위 zlib, XZ다. 모든 평가는 원본 바이트와 대조한다.",
          '', '|표|열 단위 B|식 적용 후 B|XZ B|판정|','|---|---|---|---|---|']
    for entry in book['history'][-4:]:
        s=entry.get('results')
        if s:
            answer='통과' if entry['passed'] else '보류'
            rows.append(f"|{entry['file']}|{s['transposed']}|{s['stored']}|{entry['xz']}|{answer}|")
        else: rows.append(f"|{entry['file']}|—|—|—|조건 밖|")
    return rows+['','']
