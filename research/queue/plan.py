"""Offline design rehearsal. No network, scheduler, or persistent state."""
from itertools import product
from pathlib import Path
from statistics import mean
import json
import random
import runpy

source = Path(__file__).resolve().parents[2] / "experiments/068/forward.py"
engine = runpy.run_path(str(source))
kinds = ("stable", "moving", "uniform", "pairs", "switch")


def build():
    cards = []
    for window, threshold, exit_loss, cooldown in product(
            (1, 2, 3, 4), (0, 2, 4, 6, 8), (1, 3, 5), (0, 2)):
        # A new policy is activated only after seeing the previous block.
        cards.append(dict(id=f"Q1-{len(cards)+1:03}", window=window,
                          threshold=threshold, exit_loss=exit_loss, cooldown=cooldown))
    random.Random(87068).shuffle(cards)
    return cards


def pending(cards, done):
    return [card for card in cards if card["id"] not in done][:5]


def simulate(deltas, card):
    active = False
    wait = total = used = 0
    recent = []
    for i, delta in enumerate(deltas):
        if active:
            total += delta
            used += 1
        recent = (recent+[delta])[-card["window"]:]
        if i+1 == len(deltas):
            break
        if active and delta <= -card["exit_loss"]:
            active = False
            total -= 4
            recent = []
            wait = card["cooldown"]
        elif not active:
            if wait:
                wait -= 1
            elif (sum(recent) > card["threshold"] and
                  all(x >= card.get("floor", -100) for x in
                      deltas[i+1-card.get("streak", 1):i+1]) and i+1 >= card.get("streak",1)):
                active = True
                total -= 4
    return total, used


def rehearsal():
    cards = build()
    assert len(cards) == len({c["id"] for c in cards}) == 120
    assert cards == build()
    done = set()
    first = pending(cards, done)
    assert first == pending(cards, done)  # simulated interruption before save
    for _ in range(24):
        batch = pending(cards, done)
        assert len(batch) == 5
        done.update(c["id"] for c in batch)
    assert pending(cards, done) == []
    assert pending(cards+[dict(id="Q2-001")], done) == [dict(id="Q2-001")]
    assert simulate([5, -3, 12], dict(window=1, threshold=0, exit_loss=1, cooldown=2)) == (-11, 1)
    for kind in kinds:
        data = [list(engine["compare"](engine["stream"](kind, s))) for s in range(800, 810)]
        controls = [engine["evaluate"](kind, s)[2] for s in range(800, 810)]
        assert all(sum(x) == engine["evaluate"](kind, s)[0] for s,x in enumerate(data,800))
        scores = [[simulate(x,c) for x in data] for c in first]
        print(kind, "prior", mean(controls), "first five (mean savings, active blocks)",
              [(mean(v for v,_ in group),sum(n for _,n in group)) for group in scores])
    print("PASS", [c["id"] for c in first])


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--list"]:
        print(json.dumps(build(), indent=2))
    else:
        rehearsal()
