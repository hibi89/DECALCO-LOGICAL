from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(channel="msedge",headless=True)
    p=browser.new_page()
    p.set_default_timeout(4000)
    errors=[]
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.goto(Path(__file__).with_name("index.html").resolve().as_uri())
    def card():return p.evaluate("R.card")
    for i,(w,h) in enumerate([(13,17),(17,13),(41,81),(81,81)]):
        p.select_option("#size",index=i)
        print(card())
        assert card()["trial"]==w*h+2*min(w,h)-5
    p.click("#fail")
    print(card())
    assert card()["total"]>card()["base"]
    p.click("#end")
    old=card()
    with p.expect_download() as download:p.click("#save")
    f=Path(tmp)/"test.json"
    download.value.save_as(f)
    p.click("#transfer")
    print(card())
    p.select_option("#mode",index=1)
    marks=card()["marks"]
    p.fill("#seed","99")
    p.press("#seed","Tab")
    assert card()["marks"]!=marks
    p.set_input_files("#upload",f)
    p.wait_for_selector("text=재계산 결과 일치",timeout=4000)
    assert card()==old
    p.set_viewport_size({"width":375,"height":810})
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors,errors
    browser.close()
