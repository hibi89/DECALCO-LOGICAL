"""From repository root run python -m prototypes.demo 4 5"""
from argparse import ArgumentParser
from library.dl001 import trace, visits

if __name__ == "__main__":
    parser = ArgumentParser()
    for arg in ("width", "height"):
        parser.add_argument(arg, type=int)
    args = parser.parse_args()
    w, h = args.width, args.height
    if not (2 <= w <= 1000 and 2 <= h <= 1000):
        parser.error("demo dimensions must be between 2 and 1000")
    first = {}
    for n, point in enumerate(trace(w, h), 1):
        first.setdefault(point, n)
    if len(first) != w*h or max(first.values()) != visits(w,h):
        raise RuntimeError("coverage mismatch")
    print(f"{w} x {h} | {len(first)} cells | {n} visits | {n-1} moves")
    if max(w,h) <= 16:
        for y in range(h):
            print(" ".join(f"{first[x,y]:3}" for x in range(w)))
