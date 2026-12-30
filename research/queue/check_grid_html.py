"""Run an exported calculator in a clean Edge context."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_relation import walk

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='msedge',headless=True)
    p = browser.new_page(viewport=dict(width=360,height=820))
    errors = []
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(Path(sys.argv[1]).resolve().as_uri())
    for name,w,h,k,allowed in [('inside',19,15,11,True),('outside',19,15,12,False),
                               ('short',23,14,11,False)]:
        p.click('#'+name)
        guess = p.inner_text('#guess')
        actual = p.inner_text('#actual')
        observed = walk(w,h,k)
        assert actual == (str(observed) if observed else '한도 도달')
        assert guess==(actual if allowed else '보류')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(name,guess,actual)
    p.fill('#k','1000')
    assert p.inner_text('#guess')=='—'
    assert not errors,errors
    browser.close()
