import csv
from collections import defaultdict
groups=defaultdict(list)
for r in csv.DictReader(open('results.csv')):
    groups[int(r['w']),int(r['h'])].append(r)
pairs=0
for key,rows in groups.items():
    rows.sort(key=lambda r:int(r['k']))
    assert len({int(r['bottom_turns']) for r in rows})==1,key
    for a,b in zip(rows,rows[1:]):
        assert int(b['finish'])-int(a['finish'])==-23,(key,a,b)
        pairs+=1
print(len(sum((list(x) for x in groups.values()),[])),'rows;',pairs,'adjacent pairs; constant turn count within each grid')
