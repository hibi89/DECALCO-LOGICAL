import sys,json
sys.path.insert(0,'../057')
from budget import design
plans={}
for k in range(3,161):
    w,h,m=design(81,81,k)
    plans[k]=[[x,y,v] for (x,y),v in m.items()]
print(json.dumps(plans,separators=(',',':')))
