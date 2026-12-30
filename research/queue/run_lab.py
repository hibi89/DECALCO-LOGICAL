"""CLI for the same experiments as studio.pyw."""
import argparse
import json
from pathlib import Path
import bench


def samples(domain):
    root=bench.ROOT/'examples'
    if domain in ('cache','order','grid'): return root/'train.json',root/(domain+'.json')
    suffix='.json' if domain=='sequence' else '.csv'
    return tuple(root/(domain+'-'+k+suffix) for k in ('train','test'))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('domain',choices=list(bench.LABELS))
    for name in ('train','test','feedback','record','export','packet'):
        p.add_argument('--'+name,type=Path)
    p.add_argument('--fee',type=int,default=0)
    p.add_argument('--seed',type=int,default=87)
    a=p.parse_args()
    train,test=samples(a.domain)
    packet={} if a.packet else None
    report=bench.conduct(a.domain,a.train or train,a.test or test,a.fee,a.seed,a.feedback,packet)
    if a.packet:
        if not packet: p.error('번호 검산은 문서 보관 입력만 지원합니다.')
        import receipt
        receipt.verify(packet)
        receipt.save(packet,a.packet)
    print(bench.explain(report))
    if a.record:
        with a.record.open('x',encoding='utf8') as f: json.dump(report,f,ensure_ascii=False)
    if a.export: bench.save(report,a.export)


if __name__=='__main__': main()
