"""Select numerical research questions from published experiment tables."""
import csv
import itertools
import random
import zlib
from pathlib import Path
import sequence

ROOT = Path(__file__).resolve().parents[2]


def streams():
    found = {}
    for path in sorted((ROOT/'experiments').glob('*/*.csv')):
        if path.is_symlink() or path.stat().st_size>3_000_000:
            continue
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader = csv.reader(f)
            headers = next(reader,[])
            rows = list(itertools.islice(reader,8192))
        if len(rows)<300 or not all(len(row)==len(headers) for row in rows): continue
        for name,column in zip(headers,zip(*rows)):
            if name.lower() in ('seed','id','index','step','round'): continue
            try: values = sequence.checked([int(v) for v in column])
            except ValueError: continue
            if len(set(values[:len(rows)//2]))<5: continue
            key = path.relative_to(ROOT).as_posix()+'#'+name
            found[key]=values
    return found


def ask(data,book):
    # Source choice may use the first half only. Cross-experiment priorities are
    # based on the first half of each possible target, never its evaluation suffix.
    keys = sorted(data)
    n = book['total']
    if len(keys)<2: raise ValueError('insufficient streams')
    rng = random.Random(71101+n)
    unused = [k for k in keys if k not in book['visited']]
    if not unused:
        unused = keys
        book['visited']=[]
    options = rng.sample(unused,min(10,len(unused)))
    def opportunity(k):
        x = data[k][:len(data[k])//2]
        return min(len(sequence.encode(x,p)) for p in [(),(1,),(1,1)])/len(x)
    source = max(options,key=opportunity)
    targets = [k for k in keys if k.split('/')[1]!=source.split('/')[1]]
    if not targets: raise ValueError('need two experiments')
    picked = rng.sample(targets,min(12,len(targets)))
    return source,picked


def evaluate(data,book):
    source,picked = ask(data,book)
    xs = data[source]
    cut = len(xs)//2
    inherited = book['memory']+book['hypotheses']
    learned,trials = sequence.discover(xs[:cut],inherited)
    ranking = []
    for key in picked:
        stream = data[key]
        _,probe = sequence.choose(stream[:len(stream)//2],learned)
        ranking.append((probe['family_saved']/probe['n'],key))
    target = max(ranking)[1]
    # Freeze before examining either suffix. Report raw losses before fallback.
    _,local = sequence.choose(xs[cut:],learned)
    ys = data[target]
    _,external = sequence.choose(ys[len(ys)//2:],learned)
    passed = min(local['saved'],external['saved'])>0 and len(learned)>0
    used = [x for x in inherited if x in [v['lags'] for v in trials]]
    if passed:
        book['memory'] = ([learned]+[m for m in book['memory'] if m!=learned])[:6]
    # Learn from failure: carry the simpler winning factors into later proposals.
    for x in (local,external):
        op = x['chosen']
        if x['family_saved']>0 and op!=learned and isinstance(op,list):
            book['hypotheses'] = ([op]+[m for m in book['hypotheses'] if m!=op])[:6]
    result = dict(n=book['total']+1,source=source,target=target,rule=learned,
                  attempts=trials,local=local,external=external,passed=passed,
                  candidates=picked,considered=used,zlib=zlib.ZLIB_RUNTIME_VERSION)
    book['visited'].append(source)
    book['total']+=1
    book['passes']+=int(passed)
    book['history']=(book['history']+[result])[-20:]
    return result


def tick(state):
    book = state.setdefault('mine',dict(total=0,passes=0,visited=[],memory=[],hypotheses=[],history=[]))
    data = streams()
    book['available'] = len(data)
    for _ in range(min(4,len(data))):
        result = evaluate(data,book)
        result.update(run=state['evolution']['run'],sha=state['evolution']['history'][-1]['sha'])


def release(book,dest):
    if book['memory']:
        sequence.export(book['memory'][0],dest/'series_tool.py')


def summary(book):
    rows = ['## Q7 · 공개 실험 자료의 정수열 압축','',
            f"후보 열 {book['available']}개 · 누적 질문 {book['total']}개 · 두 평가를 통과한 사례 {book['passes']}개",
            '기준은 이진 원본·1차·2차 차분·십진 문자열·간격의 약수를 각각 zlib로 압축한 최소 크기다. 음수면 더 작은 대안을 쓴다. 숫자만 복원하며 CSV 형식은 대상에서 제외한다.',
            '', '|원본|다른 실험|차분 간격|원본 뒷부분 절감 B|다른 열 뒷부분 절감 B|',
            '|---|---|---|---|---|']
    for r in reversed(book['history'][-4:]):
        def label(k): return k.removeprefix('experiments/').replace('|','/')
        rows.append(f"|{label(r['source'])}|{label(r['target'])}|{r['rule']}|{r['local']['saved']}|{r['external']['saved']}|")
    return rows+['','']
