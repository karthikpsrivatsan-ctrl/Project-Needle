import pathlib, os, sys
from playwright.sync_api import sync_playwright

with sync_playwright() as b:
    browser = b.chromium.launch(executable_path=os.getenv("CHROME") or None)
    p = browser.new_page(viewport={"width": 1350, "height": 920})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(pathlib.Path("Needle.html").resolve().as_uri())
    assert p.locator(".card").count() == 8
    p.select_option("#decision", "Investigate")
    assert "Investigate" in p.locator(".card").first.inner_text()
    for i in [1, 3, 2]:
        p.locator("nav button").nth(i).click()
    p.fill("#query", "wheel")
    p.keyboard.press("Enter")
    assert (
        "caster" in p.locator("#matches").inner_text()
        or "wheel" in p.locator("#matches").inner_text()
    )

    def upload(f):
        p.locator("button.primary").first.click()
        p.set_input_files("#file", f)
        p.locator("#modal").wait_for(state="hidden", timeout=90000)

    upload(
        dict(
            name="reviews.csv",
            mimeType="text/csv",
            buffer=b'id,product,text,rating\n1,A,"Wheel fell off, today",4\n2,B,"good",5',
        )
    )
    assert "1 of 2" in p.locator("#detail").inner_text()
    with p.expect_download() as d:
        p.click("text=Export findings")
    assert "Wheel fell off, today" in d.value.path().read_text()
    upload(
        dict(
            name="items.jsonl",
            mimeType="text/plain",
            buffer=b'{"text":"broken wheel"}\n{"text":"broken wheel"}',
        )
    )
    assert p.evaluate("skipped") == 1
    p.set_viewport_size({"width": 390, "height": 800})
    assert p.evaluate("document.body.scrollWidth") == 390
    if len(sys.argv) > 1:
        upload(sys.argv[1])
        print(p.evaluate("[data.length,skipped,groups.length]"))
    assert not errors, errors
    print("Browser checks passed")
    browser.close()
