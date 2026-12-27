"""One-pass selection for a confirmed batch. Pure function, no persistent state."""

def minimum_marks(cache, requests, capacity):
    """Return mandatory pre-touches in oldest-first order.

    cache: distinct hashable keys from least to most recently used.
    requests: exact, fixed read order. Use only with equal-size LRU slots.
    """
    if type(capacity)!=int or capacity<1:
        raise ValueError('capacity must be a positive integer')
    cache=tuple(cache)
    newer=set(cache)
    if len(newer)!=len(cache) or len(cache)>capacity:
        raise ValueError('invalid LRU state')
    first=list(dict.fromkeys(requests))
    if len(first)>capacity:
        raise ValueError('split requests into smaller batches')
    pos={x:i for i,x in enumerate(first)}
    chosen=[]
    for x in cache:
        newer.remove(x)
        if x not in pos:continue
        ahead=newer.union(chosen,first[:pos[x]])
        if len(ahead)>=capacity:chosen.append(x)
    return chosen
