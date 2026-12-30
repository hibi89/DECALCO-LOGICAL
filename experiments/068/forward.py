"""Compare the frozen demo policy to LRU on future blocks, using IDs only."""
import random
from collections import OrderedDict
from statistics import mean

def stream(kind, seed):
    rng = random.Random(seed)
    for block in range(12):
        moving = kind == "moving" or (kind == "switch" and block >= 6)
        if kind == "uniform":
            yield [rng.randrange(20) for _ in range(20)]
        elif kind == "pairs":
            yield [x for _ in range(10) for x in [rng.randrange(20)] * 2]
        else:
            hot = 4 * block if moving else 0
            yield [hot+rng.randrange(4) for _ in range(16)] + [
                f"x{block}-{i}" for i in range(4)]

def compare(blocks):
    lru, rule = OrderedDict(), OrderedDict()
    history = []
    for block in blocks:
        a = b = 0
        for x in block:
            if x in lru:
                lru.move_to_end(x)
            else:
                a += 1
                if len(lru) == 4:
                    lru.popitem(last=False)
                lru[x] = None
            if x in rule:
                rule.move_to_end(x)
            else:
                b += 1
                if len(rule) < 4 or history.count(x) >= 2:
                    if len(rule) == 4:
                        rule.popitem(last=False)
                    rule[x] = None
            history = (history + [x])[-8:]
        yield a-b

def evaluate(kind, seed, threshold=0, window=1):
    # Both policies retain shadow state. Charge all missing payloads when switching.
    # At the start of any block at most four documents could be missing.
    prev = active = False
    total = switches = raw = 0
    recent = []
    for delta in compare(stream(kind, seed)):
        if prev != active:
            switches += 1
        active = prev
        if active:
            total += delta
        raw += delta
        recent = (recent+[delta])[-window:]
        prev = sum(recent) > threshold
    return raw, total, total-4*switches

if __name__ == "__main__":
    for kind in ("stable", "moving", "uniform", "pairs", "switch"):
        results = [evaluate(kind, seed) for seed in range(500,600)]
        for name, values in zip(("fixed", "prior", "charged"), zip(*results)):
            print(kind, name, mean(values), sum(v>0 for v in values),
                  values.count(0), sum(v<0 for v in values), min(values))
        for threshold in (0, 4):
            scores = [evaluate(kind, seed, threshold)[2] for seed in range(600,700)]
            print(kind, "new", threshold, mean(scores), sum(v>0 for v in scores),
                  scores.count(0), sum(v<0 for v in scores), min(scores))
        for threshold, window in [(0,1),(8,3)]:
            scores = [evaluate(kind, seed, threshold, window)[2] for seed in range(700,800)]
            print(kind, "final", threshold, mean(scores), sum(v>0 for v in scores),
                  scores.count(0), sum(v<0 for v in scores), min(scores))
