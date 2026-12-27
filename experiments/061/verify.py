import csv,sys
sys.path.insert(0,'../038')
from routes import run
rows=list(csv.DictReader(open('remaining.csv')))
assert len(rows)==82240
import random
check=[max((r for r in rows if len(r['kept'].split('|'))==k),key=lambda r:int(r['without'])) for k in [1,2,3]]
check.extend(random.Random(61001).sample(rows,24))
check.append(next(r for r in rows if r['kept']=='54|61'))
for r in check:
    m={(int(i),0):1 for i in r['kept'].split('|') if i}
    assert run(81,81,m,2000000)[0]==6722+int(r['without'])
    assert run(81,81,{**m,(80,0):2},2000000)[0]==6722+int(r['with_end'])
print(check[:3],check[-1])
