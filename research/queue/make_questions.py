"""Run a bounded, offline copy of the Q13/Q14 question generator."""
import argparse
import json
from pathlib import Path
import worlds
import recombine


def run(folder,rounds):
    folder.mkdir(exist_ok=False)
    s={'evolution':{'run':'offline'}}
    for i in range(rounds):
        r=worlds.tick(s)
        recombine.tick(s)
        d=folder/str(i+1)
        d.mkdir()
        (d/'question.json').write_text(json.dumps(r,indent=1),encoding='utf8')
        if s['recombine']['latest']:
            (d/'fragments.json').write_text(json.dumps(s['recombine']['history'][-1],indent=1),encoding='utf8')
        worlds.release(s['worlds'],d)
        recombine.release(s['recombine'],d)
        lines=worlds.summary(s['worlds'])+recombine.summary(s['recombine'])
        (d/'result.md').write_text('\n'.join(lines),encoding='utf8')
        print(i+1,r['seed'],r['winner'],r['passed'],flush=True)
    return s


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--rounds',type=int,default=2)
    args=parser.parse_args()
    if not 1<=args.rounds<=100: parser.error('rounds: 1..100')
    run(args.output,args.rounds)
