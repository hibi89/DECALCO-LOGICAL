"""Build a portable local workbench from tracked sources and public examples."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import csv
import random
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def build(dest):
    out=Path(dest)
    out.mkdir(exist_ok=False)
    samples=out/'examples'
    samples.mkdir()
    (samples/'history.json').write_bytes((ROOT/'experiments/084/history.json').read_bytes())
    for f in ('trace_lab.py','trace_window.py','trace_tool.tpl','allocator.py','transfer.py','reduction.py','witness.py','explain_rule.py'):
        (out/f).write_bytes((HERE/f).read_bytes())
    (out/'chain.html').write_bytes((ROOT/'experiments/080/index.html').read_bytes())
    files=['bench.py','studio.pyw','forge.py','cache_scores.py','cache_audit.py','receipt.py','relation.py','sequence.py','tablecodec.py','LAB.md','run_lab.py']
    for f in files: (out/f).write_bytes((HERE/f).read_bytes())
    for f in ('planner.py','splice.py','worlds.py','recombine.py','make_questions.py','operators.py','research_window.py','try_rule.py'):
        (out/f).write_bytes((HERE/f).read_bytes())
    from check_splice import testsets
    from check_worlds import LOCKED
    import splice
    splice.export(LOCKED,out/'research_planner.py')
    example=next(case for _,case in testsets() if case['capacity']==4)
    (samples/'tasks.json').write_text(json.dumps(example),encoding='utf8')
    demo=json.loads((HERE/'demo.json').read_text())
    def sample(name,obj):
        (samples/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    sample('train',demo['train'])
    sample('cache',demo['test'])
    sample('row',dict(w=19,h=15,k=11))
    for name in ('grid','order','loss'):
        (samples/(name+'.json')).write_bytes((HERE/(name+'.json')).read_bytes())
    table=ROOT/'experiments/040/compare.csv'
    lines=table.read_bytes().splitlines(keepends=True)
    cut=(len(lines)-1)//2+1
    (samples/'table-train.csv').write_bytes(b''.join(lines[:cut]))
    (samples/'table-test.csv').write_bytes(b''.join(lines[:1]+lines[cut:]))
    with (ROOT/'experiments/014/paired.csv').open(encoding='utf8') as f:
        sample('sequence-train',[int(r['delay']) for r in csv.DictReader(f)][:318])
    with (ROOT/'experiments/058/omissions.csv').open(encoding='utf8') as f:
        sample('sequence-test',[int(r['visits_or_lower']) for r in csv.DictReader(f)][4096:8192])
    (samples/'formula-train.csv').write_bytes((ROOT/'experiments/067/results.csv').read_bytes())
    with (ROOT/'experiments/066/results.csv').open(encoding='utf8') as f:
        rows=[r for r in csv.DictReader(f) if r['observed_or_timeout'].isdigit()]
    with (samples/'formula-train.csv').open(encoding='utf8') as f:
        prior={(r['w'],r['h']) for r in csv.DictReader(f)}
    rows=[r for r in rows if (r['w'],r['h']) not in prior]
    random.Random(87).shuffle(rows)
    with (samples/'formula-test.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['w','h','k','finish'])
        for r in rows: writer.writerow([r['w'],r['h'],r['k'],r['observed_or_timeout']])
    (out/'cache.html').write_bytes((ROOT/'prototypes/loop/lab.html').read_bytes())
    import check_relation
    model=check_relation.learn()
    template=(HERE/'grid_tool.tpl').read_text(encoding='utf8')
    (out/'grid.html').write_text(template.replace('__MODEL__',json.dumps(model)),encoding='utf8')
    return out


def archive(out):
    dest=out.with_suffix('.zip')
    with ZipFile(dest,'x',compression=ZIP_DEFLATED) as zf:
        for f in sorted(out.rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                zf.write(f,f.relative_to(out.parent))
    with ZipFile(dest) as zf:
        assert zf.testzip() is None
    return dest


if __name__=='__main__':
    print(archive(build(sys.argv[1])))
