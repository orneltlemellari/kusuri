"""The downloadable replay must work without any external request."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    p = browser.new_page(viewport={"width": 1360, "height": 950}, offline=True)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
    p.set_default_timeout(3000)
    p.goto(Path("Kusuri-Demo.html").resolve().as_uri())
    assert p.locator("option").count() == 10
    for i in range(10):
        p.select_option("select", index=i)
        p.click("#run")
        assert "combine" in p.inner_text("#trace")
    p.get_by_label("H-912").uncheck()
    assert p.locator("#run").is_disabled()
    assert p.inner_text("#badge") == "Candidate"
    p.click("#reset")
    assert p.locator("#run").is_enabled()
    p.locator("#list button").nth(2).click()
    assert p.inner_text("#badge") == "Unresolved" and p.locator("#run").is_disabled()
    p.set_viewport_size({"width":375, "height":800})
    p.locator("#list button").first.click()
    p.click("#run")
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print("All ten recordings passed offline")
    browser.close()
