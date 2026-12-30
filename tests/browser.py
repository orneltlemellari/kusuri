"""Exercise the real UI with or without a local model."""

import json
import os
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright

from app import EXAMPLE, Handler, ThreadingHTTPServer
from verify import verify

with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as srv, sync_playwright() as driver:
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    browser = driver.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    page = browser.new_page(viewport={"width": 1440, "height": 1060})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(7000)
    page.goto(f"http://127.0.0.1:{srv.server_port}")
    page.wait_for_selector(
        '#status:has-text("qwen")'
        if not os.getenv("KUSURI_MODEL")
        else "#status:not(:has-text('Connecting'))"
    )
    assert page.locator(".path").count() == 2
    if "--live" in sys.argv:
        page.set_input_files("#doc", "examples/statement.pdf")
        page.wait_for_selector("#docs:has-text('statement.pdf')")
        page.click("#run")
        page.wait_for_selector("#trace article", timeout=110000)
        assert "Ollama" in page.inner_text("#trace") and "combine" in page.inner_text(
            "#trace"
        )
        page.wait_for_selector("#trace blockquote")
        assert "R-448" in page.inner_text("#trace blockquote")
        page.wait_for_selector("#history summary")
        page.set_viewport_size({"width": 1440, "height": 1120})
        page.screenshot(path="docs/desk.png")
    else:
        page.screenshot(path="/tmp/kdesk.png" if os.name != "nt" else "test.png")
    page.get_by_label("H-912").uncheck()
    page.get_by_text("Candidate", exact=True).first.wait_for()
    assert page.locator(".path").count() == 1 and not page.inner_text("#trace")
    page.fill("#note", "Look up the fee")
    with page.expect_download() as info:
        page.click("#export")
    data = json.loads(info.value.path().read_text())
    assert (
        data["excluded"] == ["H-912"]
        and data["analysis"]["count"] == 1
        and data["investigation"] is None
    )
    assert verify(data, EXAMPLE) == "Candidate"
    page.click("#reset")
    for i, status in enumerate(
        ["Ambiguous", "Candidate", "Unresolved", "Balanced", "Overpaid"]
    ):
        page.locator("#list button").nth(i).click()
        assert page.inner_text("#badge") == status
    page.set_viewport_size({"width": 375, "height": 820})
    page.locator("#list button").first.click()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.set_input_files(
        "#file", {"name": "invalid.csv", "mimeType": "text/csv", "buffer": b"bad"}
    )
    page.wait_for_selector("#error")
    assert page.inner_text("#batch") == "KS-1042"
    assert not errors, errors
    browser.close()
    srv.shutdown()
    print("UI passed")
