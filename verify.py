"""Run against a disposable restored DB, since the test saves an analyst note."""

import os, httpx
from playwright.sync_api import sync_playwright

url = "http://127.0.0.1:8787"
key = os.environ["NEEDLE_API_KEY"]
headers = {"X-API-Key": key}
assert httpx.get(url + "/api/catalog", trust_env=False).status_code == 401
assert (
    httpx.get(
        url + "/api/raw/1760", headers={"X-API-Key": "wrong"}, trust_env=False
    ).status_code
    == 401
)
assert httpx.get(
    url + "/api/graph/review/1760", headers=headers, trust_env=False
).json()
assert (
    httpx.get(
        url + "/api/summary?product=1095", headers=headers, trust_env=False
    ).status_code
    == 422
)
with sync_playwright() as b:
    browser = b.chromium.launch(executable_path=os.getenv("CHROME") or None)
    p = browser.new_page(viewport={"width": 1340, "height": 970})
    p.set_default_timeout(6500)
    err = []
    p.on("pageerror", lambda e: err.append(str(e)))
    p.goto(url)

    def login():
        p.fill("#secret", key)
        p.click("#login button")
        p.wait_for_selector("#graph button")

    login()
    p.click("text=Example · #1095")
    p.wait_for_selector("text=15.8% >> nth=0")
    p.wait_for_selector("#graph button")
    print(p.inner_text("#detail"))
    assert "68.6%" in p.inner_text("#detail") and "80.9%" in p.inner_text("#detail")
    assert "5 of 51" in p.inner_text("#detail")
    p.screenshot(path="verification.png")
    p.click("#graph button >> nth=0")
    p.wait_for_selector("#proof .entry")
    p.click("#proof .entry button >> nth=0")
    p.wait_for_selector("#payload")
    assert "mentions" in p.inner_text("#payload")
    p.click("#raw button")
    p.fill("#note", "Smoke test only")
    p.click("#decision button")
    p.wait_for_selector("#hist .entry")
    p.reload()
    login()
    p.click("text=Example · #1095")
    p.wait_for_selector("#hist .entry")
    with p.expect_download() as d:
        p.click("text=Export scope")
    assert "Runs small" in d.value.path().read_text()
    p.fill("#search", "1760")
    p.click("text=Find")
    p.wait_for_selector("text=Source 1760")
    p.set_viewport_size({"width": 390, "height": 800})
    print("width", p.evaluate("document.body.scrollWidth"))
    assert not err, err
    print("PASS")
    browser.close()
