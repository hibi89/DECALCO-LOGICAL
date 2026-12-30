import argparse
import json
from pathlib import Path

CAPACITY,FEE,RULE=__POLICY__


def compare(items,capacity=CAPACITY,fee=FEE):
    if type(capacity)!=int or not 1<=capacity<=32 or type(fee)!=int or not 0<=fee<=1000000:
        raise ValueError('capacity or fee')
    if not 1<=len(items)<=20000: raise ValueError('length')
    base,original=reference(items,capacity,None)
    reason='outside_capacity' if capacity!=CAPACITY else ('over_budget' if fee>FEE else None)
    value=None
    if not reason:
        value,candidate=reference(items,capacity,RULE)
        if value+fee>=base: reason='no_saving'
    return dict(processed=len(items),baseline=base,trial=value,fee=fee,
                chosen='LRU' if reason else 'rule',reason=reason,
                cost=base if reason else value+fee,misses=original if reason else candidate)


if __name__=='__main__':
    p=argparse.ArgumentParser(description='Offline comparison of one document ID per line.')
    p.add_argument('input',type=Path)
    p.add_argument('--capacity',type=int,default=CAPACITY)
    p.add_argument('--fee',type=int,default=FEE)
    args=p.parse_args()
    if args.input.stat().st_size>4000000: raise ValueError('input too large')
    items=[x for x in args.input.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    print(json.dumps(compare(items,args.capacity,args.fee)))
