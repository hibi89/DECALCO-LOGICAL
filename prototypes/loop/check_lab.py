"""Run the offline lab and exported tool in Edge. Only synthetic inputs."""
import json
import random
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

def reads(seq, size, rule=None):
    cache = []
    total = 0
    for i, item in enumerate(seq):
        if item in cache:
            cache.remove(item)
        else:
            total += 1
            if rule and len(cache) == size:
                period = rule["p"]
                recent = seq[max(0, i-rule["w"]):i].count(item)
                if recent < rule["k"] and not (period and total % period == 0):
                    continue
            if len(cache) == size:
                cache.pop(0)
        cache.append(item)
    return total

def verify(d):
    a, c = d["a"], d["c"]
    split = len(a)*2//3 if d["mode"] == "lab" else 0
    train, test = a[:split], a[split:]
    assert reads(train, c) == d["base"]
    if split:
        assert len(d["pool"]) == 16
        for rule in d["pool"]:
            assert reads(train, c, rule) == rule["n"]
        assert d["pool"][0]["n"] == min(r["n"] for r in d["pool"])
        assert all(d["pool"][0][k] == v for k, v in d["r"].items())
    assert reads(test, c) == d["baseline"]
    assert reads(test, c, d["r"]) == d["trial"]
    if d["counter"]:
        assert reads(d["counter"], c) < reads(d["counter"], c, d["r"])

with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page()
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(Path(__file__).with_name("lab.html").resolve().as_uri())
    def state():
        d = page.evaluate("record")
        verify(d)
        return d
    def save(button, path):
        with page.expect_download() as dl:
            page.click(button)
        dl.value.save_as(path)
    def replay():
        path = Path(tmp)/"case.json"
        save("#save", path)
        original = state()
        page.click("#bad")
        page.set_input_files("#load", path)
        page.locator("#decision").filter(has_text="후보 선택").wait_for()
        assert state() == original
        path.write_text(json.dumps(dict(original, trial=-1)), encoding="utf8")
        page.set_input_files("#load", path)
        page.locator("#error").filter(has_text="다릅니다").wait_for()
        page.click("#demo")
    def mobile():
        page.set_viewport_size({"width":360, "height":800})
        page.locator("#pool").evaluate("e=>e.open=true")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    demo = state()
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"research"/"queue"))
    from forge import replay as replay_old
    assert replay_old(demo)["selected"]=="candidate"
    page.click("#bad")
    rejected=state()
    assert replay_old(rejected)["selected"]=="LRU" and rejected["trial"]>rejected["baseline"]
    page.click("#demo")
    print(demo["r"], demo["pool"][0]["n"], demo["base"], demo["baseline"], demo["trial"],demo["counter"],flush=True)
    assert demo["selected"] == "candidate"
    page.fill("#fee","16")
    page.click("#run")
    assert state()["selected"] == "LRU" and page.is_hidden("#export")
    page.click("#demo")
    mobile()
    replay()
    page.click("#try")
    assert page.evaluate("trace.a") == demo["counter"]
    rng = random.Random(87)
    for i in range(1,33):
        a = [str(rng.randrange(2*i)) for _ in range(170)]
        page.evaluate("(d)=>{$('cap').value=d.i;$('data').value=d.a.join(' ');$('seed').value=d.i;run()}",dict(a=a,i=i))
        state()
    page.fill("#data","A")
    page.click("#run")
    assert page.is_hidden("#result")
    page.click("#demo")
    page.fill("#data",page.input_value("#data").replace("A","secret-id<script>"))
    page.click("#run")
    tool = Path(tmp)/"rule.html"
    save("#export",tool)
    assert "secret-id" not in tool.read_text(encoding="utf8")
    page.goto(tool.as_uri())
    assert state()["mode"]=="tool" and state()["r"]==demo["r"]
    mobile()
    replay()
    print("tool",state()["baseline"],state()["trial"])
    for kind in ["stable","moving","uniform","pairs"]:
        deltas = []
        for seed in range(100,150):
            rng = random.Random(seed)
            seq = []
            for block in range(12):
                hot = 4*block if kind == "moving" else 0
                if kind in ("stable","moving"):
                    seq.extend([str(hot+rng.randrange(4)) for _ in range(16)])
                    seq.extend([f"x{block}-{i}" for i in range(4)])
                elif kind == "pairs":
                    for i in range(10):
                        seq.extend([str(rng.randrange(20))]*2)
                else:
                    seq.extend([str(rng.randrange(20)) for _ in range(20)])
            page.evaluate("a=>{$('data').value=a.join(' ');run()}",seq)
            d = state()
            delta = d["baseline"]-d["trial"]
            assert (d["selected"]=="candidate") == (delta>0)
            deltas.append(delta)
        print(kind,sum(x>0 for x in deltas),deltas.count(0),sum(x<0 for x in deltas),sum(deltas)/50,min(deltas),max(deltas))
    page.click("#demo")
    page.fill("#cap","5")
    page.click("#run")
    assert state()["selected"]=="LRU"
    page.click("#demo")
    page.click("#try")
    bad = state()
    print("loss",bad["baseline"],bad["trial"])
    assert bad["trial"]>bad["baseline"] and bad["selected"]=="LRU"
    page.fill("#data","A B C D")
    page.click("#run")
    assert state()["selected"]=="LRU"
    assert not errors, errors
    browser.close()
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_bytes(tool.read_bytes())
    print("PASS")
