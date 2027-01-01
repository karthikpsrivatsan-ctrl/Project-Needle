"""Run only against a disposable instance. This saves a decision and imports a dataset."""

import os, uuid
from playwright.sync_api import sync_playwright

url = "http://127.0.0.1:8787"
key = os.environ["NEEDLE_API_KEY"]
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROME"), args=["--no-sandbox"]
    )
    p = browser.new_page(viewport={"width": 1360, "height": 930})
    p.set_default_timeout(15000)
    p.on("pageerror", lambda e: print("UI ERROR", e))
    assert p.request.get(url + "/api/catalog").status == 401
    p.goto(url)
    p.get_by_label("API key").fill(key)

    def click(s):
        p.get_by_role("button", name=s, exact=True).last.click()

    click("Open workspace")
    p.get_by_text("22,626 reviews").wait_for()
    p.evaluate("document.fonts.ready")
    if os.getenv("NEEDLE_SHOTS"):
        p.screenshot(path="desktop.png")
    click("Guide")
    click("Try Dresses #1095")
    p.get_by_text("323 reviews", exact=True).wait_for()
    p.get_by_text("15.8%", exact=True).first.wait_for()
    click("How it matched")
    click("Read reviews")
    p.locator("article mark").first.wait_for()
    p.get_by_text("View raw row & links").first.click()
    p.locator("article pre").first.wait_for()
    click("Close")
    p.locator(".detail .controls button").last.click()
    p.get_by_label("Note", exact=True).fill("Check measurements")
    p.locator("dialog form button").click()
    p.locator("dialog").wait_for(state="detached")
    p.get_by_text("Decisions (").first.wait_for()
    p.locator(".detail .controls button").last.click()
    p.locator("dialog article p").first.wait_for()
    click("Close")
    p.set_viewport_size({"width": 390, "height": 844})
    if os.getenv("NEEDLE_SHOTS"):
        p.screenshot(path="mobile.png")
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    click("Import CSV")
    p.get_by_label("New dataset name").fill(uuid.uuid4().hex[:10])
    data = b"category,product_id,body,stars,recommended\nCoats,27,It runs small,2,no\nCoats,27,It runs small,2,no\n"
    p.locator("input[type=file]").set_input_files(
        {"name": "new.csv", "mimeType": "text/csv", "buffer": data}
    )
    click("Import 2 rows")
    p.get_by_text("1 review added", exact=False).wait_for()
    p.get_by_text("100.0%", exact=True).first.wait_for()
    # Ensure a second upload appends only new rows and invalid input rolls back.
    headers = {"X-API-Key": key}
    catalog = p.request.get(url + "/api/catalog", headers=headers).json()
    assert len(catalog["products"]) > 1
    headers["X-Workspace"] = catalog["spaces"][-1]["id"]

    def upload(text):
        return p.request.post(
            url + "/api/import",
            headers=headers,
            data={
                "filename": "extra.csv",
                "text": text,
                "columns": {
                    "category": "category",
                    "product": "product_id",
                    "rating": "stars",
                    "text": "body",
                    "recommended": "recommended",
                },
            },
        )

    assert upload(data.decode()).status == 422
    assert upload(data.decode() + "Coats,27,Other,8,no\n").status == 422
    r = upload(data.decode() + "Coats,27,This runs large,4,yes\n")
    assert r.ok and r.json()["added"] == 1
    click("Refresh")
    p.get_by_text("2 reviews", exact=True).wait_for()
    assert (
        p.request.get(url + "/api/summary?product=1095", headers=headers).status == 422
    )
    print("Passed")
    browser.close()
