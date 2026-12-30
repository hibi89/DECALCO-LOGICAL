"""Local lab. No network, subprocesses, file writes to inputs or command evaluation."""
import json
import lzma
from pathlib import Path
import random
import time
import tracemalloc

import forge
import cache_scores
import relation
import sequence
import tablecodec

VERSION = 'lab-1'
LABELS = {'cache':'문서 보관','order':'작업 순서','grid':'격자 방문 기록',
          'sequence':'정수열 압축','table':'CSV 압축','formula':'표의 관계식'}
ROOT = Path(__file__).resolve().parent


def text_input(path,limit=3000000):
    if path.stat().st_size>limit: raise ValueError('입력 파일이 너무 큽니다.')
    return path.read_text(encoding='utf-8-sig')


def same_trial(item,trial):
    if item.get('domain')==trial.get('domain')=='cache':
        return item.get('items')==trial.get('items') and item.get('capacity')==trial.get('capacity')
    return dict(item,fee=trial['fee'])==trial


def prepare_policy(source,trial,seed,previous=None):
    train=[forge.prepare(x) for x in source]
    rechecks=[]
    if not train: raise ValueError('학습 사례를 넣으세요.')
    if previous:
        old=previous['evidence']
        if old['result']['saving']>=0: raise ValueError('손해가 난 기록을 선택하세요.')
        witness=forge.loss_case(old['case'],old['program'],old['result'])
        if any(same_trial(item,trial) for item in (old['case'],witness,old['counterexample'])):
            raise ValueError('이전 실패와 다른 평가 사례를 넣으세요.')
        rechecks=[forge.prepare(old['case']),forge.prepare(witness)]
    parents=['recent','near','hot','quiet','repeat','dense']
    if previous: parents.append(previous['evidence']['program'])
    methods={}
    for i,name in enumerate(('random','mutate','cross')):
        pool=forge.generate(seed+i,parents,name,12)
        methods[name]=pool
    if previous:
        methods['repair']=list(forge.ATOMS)
    stats=None
    if trial['domain']=='cache' and all(p[0]['domain']=='cache' for p in train+rechecks):
        methods,stats=cache_scores.score(methods,train,rechecks)
    else:
        for name,pool in methods.items():
            methods[name]=[dict(expr=e,score=sum(forge.compare(t,e) for t in train),
                                replay=[forge.compare(t,e) for t in rechecks]) for e in pool]
    winner=max((item for group in methods.values() for item in group),
               key=lambda x:(all(v>=0 for v in x['replay']),x['score'],-len(str(x['expr']))))
    return winner,methods,stats,[p[0] for p in rechecks]


def policy(domain,payload,fee,seed,previous=None):
    source=payload['train']
    trial=dict(payload['test'],fee=fee)
    if trial.get('domain')!=domain: raise ValueError('시험 입력 분야가 다릅니다.')
    if not 1<=len(source)<=16: raise ValueError('학습 사례는 1~16개까지 지원합니다.')
    if any(same_trial(c,trial) for c in source):
        raise ValueError('학습과 평가에 같은 사례를 쓸 수 없습니다.')
    winner,methods,stats,rechecks=prepare_policy(source,trial,seed,previous)
    expr=winner['expr']
    proof=forge.evidence(trial,expr)
    result=proof['result']
    if forge.replay(proof)!=result: raise ValueError('재생 실패')
    if stats: cache_scores.check_winner(winner,source,rechecks,trial,proof)
    ok=winner['score']>0 and result['saving']>0 and all(v>=0 for v in winner['replay'])
    score=dict(base=result['base'],trial=result['base']-result['saving'],
               unit='준비 횟수' if domain=='order' else '읽기 환산 횟수',
               accepted=ok,processed=result['processed'],rule=expr)
    return dict(score=score,evidence=proof,methods=methods,training_score=winner['score'],reuse=stats,
                prior_used=bool(previous),prior_savings=winner['replay'])


def numeric(payload,fee):
    train,test=payload['train'],payload['test']
    if train==test: raise ValueError('학습 자료와 다른 평가 자료를 넣으세요.')
    rule,tried=sequence.discover(train[:8192])
    blob,report=sequence.choose(test,rule)
    if sequence.decode(blob)!=test: raise ValueError('숫자 복원 실패')
    base=report['trial']+report['saved']
    score=dict(base=base,trial=report['trial']+fee,unit='바이트',accepted=report['saved']>fee,
               processed=len(test),rule=rule)
    return dict(score=score,methods=tried,evidence=report)


def csv_test(domain,train,test,fee,seed):
    original=test.read_bytes()
    if len(original)>tablecodec.MAX or train.stat().st_size>tablecodec.MAX:
        raise ValueError('최대 3 MB까지 지원합니다.')
    if train.read_bytes()==original: raise ValueError('같은 CSV를 양쪽에 쓸 수 없습니다.')
    trials=relation.discover(relation.load(train),seed)
    frozen=[r['model'] for r in trials if r.get('errors')==0]
    if domain=='table':
        blob,report=tablecodec.pack(original,frozen)
        if tablecodec.decode(blob)!=original: raise ValueError('원본 바이트 불일치')
        report['xz']=len(lzma.compress(original))
        base=min(report['plain_zlib'],report['transposed'] or report['compressed'],report['xz'])
        score=dict(base=base,trial=len(blob)+fee,unit='바이트',
                   accepted=bool(report['rules']) and len(blob)+fee<base,
                   processed=len(original),rule=frozen)
        return dict(score=score,evidence=report,methods=trials)
    data=relation.load(test)
    verified=[]
    failures=[]
    for model in frozen:
        columns=sorted({k for _,term in model['terms'] for k in term})
        if not all(k in data for k in columns+[model['target']]): continue
        actual=data[model['target']]
        observed=[({k:data[k][j] for k in columns},y) for j,y in enumerate(actual)]
        if len(observed)<12: continue
        random.Random(seed).shuffle(observed)
        split=len(observed)//2
        try: guarded,errors=relation.boundary(model,observed[:split])
        except ValueError: continue
        accepted=[(row,y) for row,y in observed[split:] if relation.admitted(guarded,row)]
        wrong=[(row,y) for row,y in accepted if relation.predict(guarded,row)!=y]
        stats=dict(rule=guarded,fit_errors=errors,seen=len(observed)-split,
                   allowed=len(accepted),wrong=len(wrong),first=wrong[:1])
        if (not wrong and not errors and len(accepted)>=6 and
                len(set(y for row,y in accepted))>=3):
            verified.append(stats)
        else: failures.append(stats)
    winner=max(verified,key=lambda x:x['allowed']) if verified else None
    score=dict(base=None,trial=None,unit='관측 행',accepted=bool(winner),
               processed=winner['allowed'] if winner else 0,rule=winner['rule'] if winner else None)
    return dict(score=score,evidence=dict(matches=verified,failures=failures),methods=trials)


def conduct(domain,train,test,fee,seed,record=None,packet=None):
    if type(fee)!=int or not 0<=fee<=1000000 or not 0<=seed<=99999999: raise ValueError('비용·시드 범위를 확인하세요.')
    if domain not in LABELS: raise ValueError('지원하지 않는 분야입니다.')
    previous=None
    if record:
        previous=json.loads(text_input(record,8000000))
        if domain not in forge.DOMAINS or previous.get('lab')!=VERSION:
            raise ValueError('이전 실험실의 규칙 기록이 필요합니다.')
        forge.replay(previous['evidence'])
    start=time.perf_counter()
    tracemalloc.start()
    try:
        if domain in ('table','formula'):
            result=csv_test(domain,train,test,fee,seed)
        else:
            a=json.loads(text_input(train))
            b=json.loads(text_input(test))
            if domain=='sequence': result=numeric(dict(train=a,test=b),fee)
            else: result=policy(domain,dict(train=a if isinstance(a,list) else [a],test=b),fee,seed,previous)
        peak=tracemalloc.get_traced_memory()[1]
    finally: tracemalloc.stop()
    result.update(lab=VERSION,domain=domain,seed=seed,fee=fee,
                  measured=dict(ms=round((time.perf_counter()-start)*1000,1),peak=peak))
    if packet is not None and result.get('reuse'):
        import receipt
        try: numbered=receipt.record(a if isinstance(a,list) else [a],previous,result)
        except ValueError: pass
        else: packet.update(numbered)
    return result


def save(report,dest):
    if not report['score']['accepted']: raise ValueError('검증 기준을 통과하지 못했습니다.')
    if dest.exists(): raise ValueError('새 파일 이름을 선택하세요.')
    domain=report['domain']
    exporter={'table':tablecodec.export,'sequence':sequence.export,'formula':relation.export}.get(domain,forge.export)
    exporter(report['score']['rule'],dest)


def explain(report):
    s=report['score']
    lines=[LABELS[report['domain']]+'  ·  '+('연구용 후보' if s['accepted'] else '채택 보류')]
    if s['base'] is not None:
        lines.append(f"기준 {s['base']:,}  /  후보 {s['trial']:,}  /  순절감 {s['base']-s['trial']:+,} {s['unit']}")
    if report['domain'] in forge.DOMAINS:
        proof=report['evidence']
        count=sum(map(len,report['methods'].values()))
        lines.append(f"{count}개 후보 비교 · 학습 점수 {report['training_score']} · 처리 {s['processed']}건")
        if report.get('reuse'):
            stats=report['reuse']
            lines.append(f"학습·재검사 {stats['required']}회 중 {stats['simulated']}회 계산 · 선택 규칙 별도 검산 완료")
        lines.append('기존 사례와 검산 사례의 새 순절감  '+str(report['prior_savings']) if report['prior_used'] else '이전 반례 없음')
        if 'counterexample' in proof:
            c=proof['counterexample']
            info=proof['diagnosis']
            lines.append(f"비용 차감 전 {info['gross']:+d}회 · 추가 비용 {info['fee']}회")
            if info['reason']=='fee':
                lines.append('추가 비용을 빼면 손실이 없습니다. 원본을 그대로 보존했습니다.')
            else:
                lines.append(f"추가 비용 없이도 손해가 남는 사례  {len(c.get('items',[])) or '격자'}")
            if 'admit_once' in info:
                probe=info['admit_once']
                lines.append(f"보관하지 않은 요청 {probe['available']}건 중 {probe['checked']}건을 한 번씩 바꿔 봤습니다.")
                best=probe['best']
                if best and best['gain']>0:
                    lines.append(f"{best['index']+1}번째 요청을 한 번만 보관하면 {best['first_effect']+1}번째부터 읽기 여부가 달라지고 총 {best['gain']}회 덜 읽습니다.")
                else:
                    lines.append('시험한 단일 변경에서는 읽기 수가 줄지 않았습니다.')
    if report['domain']=='formula':
        lines.append(f"별도 자료에서 조건을 지킨 행 {s['processed']}개 · 채택한 식의 허용 구간 내 오류 0개" if s['rule'] else '검증 가능한 관계식을 찾지 못했습니다.')
        if s['rule']: lines.append(relation.describe(s['rule']))
    if report['domain']=='table':
        lines.append('원본 전체 바이트 복원 확인 · 기준은 zlib, 열 단위, XZ 중 최소')
    if report['domain']=='sequence': lines.append('전체 숫자 복원 확인 · 간격의 약수도 대조')
    lines.append(f"검사 포함 {report['measured']['ms']} ms · Python 할당 최고 {report['measured']['peak']/1024:,.1f} KiB")
    lines.append('규칙  '+json.dumps(s['rule'],ensure_ascii=False))
    return '\n\n'.join(lines)
