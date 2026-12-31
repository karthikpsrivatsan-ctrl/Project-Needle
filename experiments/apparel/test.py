from playwright.sync_api import sync_playwright
from pathlib import Path
import os

with sync_playwright() as b:
    browser = b.chromium.launch(
        executable_path=os.getenv("CHROME") or None, args=["--no-sandbox"]
    )
    p = browser.new_page(viewport={"width": 1350, "height": 920})
    p.set_default_timeout(3500)
    p.on("pageerror", lambda e: print(e))
    p.goto(Path("Needle-Voice.html").resolve().as_uri())
    print(p.evaluate("[classes.length,rows.length,groups[1].count]"))
    p.screenshot(path="/tmp/v.png")
    p.click("text=Trace a review")
    p.click("text=Explore dress")
    print(p.locator("#detail").inner_text()[:470])
    assert p.evaluate("rows.length") == 323
    p.select_option("#detail select", "Does not recommend")
    p.click("#tools button >> text=Ideas")
    p.select_option("#csel", "Knits")
    p.click("text=Feelings")
    with p.expect_download() as dl:
        p.click("text=Export brief")
    print(dl.value.path().stat().st_size)
    p.click("text=Product quality")
    p.click("#bench td button >> nth=0")
    p.set_viewport_size({"width": 390, "height": 800})
    print(p.evaluate("document.body.scrollWidth"))
    browser.close()
