"""Offline, exact, equal-size LRU. No files are opened or deleted by the planner."""
def demotions(cache,requests,capacity):
    """Return keys to move to the oldest end, in execution order."""
    if type(capacity)!=int or capacity<1:raise ValueError('capacity')
    cache=tuple(cache)
    newer=set(cache)
    if len(newer)!=len(cache) or len(cache)>capacity:raise ValueError('cache')
    req=list(dict.fromkeys(requests))
    if len(req)>capacity:raise ValueError('batch too wide')
    pos={x:i for i,x in enumerate(req)}
    drop=max(0,len(newer.union(req))-capacity)
    victims=[];need=0
    for x in cache:
        newer.remove(x)
        if x not in pos:
            if len(victims)<drop:victims.append(x)
        else:
            need=max(need,len(newer.union(req[:pos[x]]))+1-capacity)
    assert need<=len(victims)
    return victims[::-1][:need]
