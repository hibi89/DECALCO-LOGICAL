"""Compare moves, not wall-clock time. Run with python -m benchmarks.compare."""
from library.dl001 import trace, visits
from pathlib import Path
import csv

def snake(w, h):
    for y in range(h):
        for x in range(w):
            yield (w-1-x if y%2 else x), y

def moves(path, w, h):
    previous = None
    seen = set()
    for i, (x,y) in enumerate(path):
        assert 0 <= x < w and 0 <= y < h
        if previous is not None:
            dx, dy = abs(x-previous[0]), abs(y-previous[1])
            assert min(dx,w-dx)+min(dy,h-dy) == 1
        previous = (x,y)
        seen.add(previous)
        if len(seen) == w*h:
            return i
    raise AssertionError("incomplete coverage")

if __name__ == "__main__":
    for bad in (0,1,-1,2.5,True):
        try:
            visits(3,bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    root = Path(__file__).resolve().parents[1]
    with (root/'experiments/011/results.csv').open() as src:
        sizes = [(int(r['width']),int(r['height'])) for r in csv.DictReader(src)]
    with Path(__file__).with_name('moves.csv').open('w', newline='') as f:
        write = csv.writer(f).writerow
        write(['width','height','DL001','snake','extra_moves'])
        for w,h in [(2,2),(2,9),(9,2),(4,5),(81,81)]+sizes:
            a = moves(trace(w,h),w,h)
            b = moves(snake(w,h),w,h)
            assert a+1 == visits(w,h) and b == w*h-1 and a-b == 2*h-1
            write([w,h,a,b,a-b])
    print(len(sizes)+5, "cases passed")
