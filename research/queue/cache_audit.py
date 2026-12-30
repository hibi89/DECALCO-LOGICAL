"""Separate cache simulator and truth tables for offline verification."""
from collections import OrderedDict
import forge


def reference(items,c,expr):
    cache = OrderedDict()
    misses = []
    for i,x in enumerate(items):
        if x in cache:
            cache.move_to_end(x)
            continue
        misses.append(i)
        if len(cache)==c:
            if expr is not None:
                tail = items[max(0,i-2*c):i]
                full = items[max(0,i-4*c):i]
                freq = tail.count(x)
                values = [freq>0,freq>1,len(set(tail))<=c,
                          x in items[max(0,i-max(1,c//2)):i],i>0 and items[i-1]==x,
                          full.count(x)>=3,len(set(items[max(0,i-c):i]))<c,
                          x in full and not freq,freq>=3,len(set(tail))>c+1]
                if not interpret(expr,dict(zip(forge.ATOMS,values))): continue
            cache.popitem(last=False)
        cache[x] = True
    return len(misses),misses


def interpret(expr,flags):
    if isinstance(expr,str): return flags[expr]
    op,l,r = expr
    index = 2*int(interpret(l,flags))+int(interpret(r,flags))
    return dict(and_='0001',or_='0111',xor_='0110',unless_='0010')[op+'_'][index]=='1'
