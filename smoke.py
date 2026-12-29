"""Run after building frontend. Requires Playwright and installed Chrome."""

import sys, threading, time
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
import uvicorn, os

os.chdir("backend")
sys.path.insert(0, os.getcwd())
from main import app

server = ThreadingHTTPServer(
    ("127.0.0.1", 5173), partial(SimpleHTTPRequestHandler, directory="../frontend/dist")
)
threading.Thread(target=server.serve_forever, daemon=True).start()
threading.Thread(
    target=uvicorn.run, args=(app,), kwargs={"port": 8000}, daemon=True
).start()
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    t = b.new_page(viewport={"width": 1440, "height": 1024})
    t.on("pageerror", lambda e: print(e))
    t.goto("http://127.0.0.1:5173")
    t.get_by_text("40,077", exact=True).wait_for()
    t.wait_for_timeout(1700)
    t.screenshot(path="../reports/dashboard.png", full_page=True)
    t.set_viewport_size({"width": 390, "height": 844})
    assert t.evaluate("document.documentElement.scrollWidth") <= 390
    for label, check in [
        ("Products", "REGENCY CAKESTAND 3 TIER"),
        ("Transactions", "Next"),
        ("Forecast", "Estimated gross sales"),
        ("Assistant", "Purchase frequency"),
    ]:
        t.get_by_role("button", name=label, exact=True).click()
        t.get_by_text(check).first.wait_for()
    t.get_by_text("Purchase frequency").click()
    t.get_by_text("Shopify", exact=False).wait_for()
    t.get_by_text("Which products generated the most revenue this quarter?").click()
    t.get_by_text("PAPER CRAFT", exact=False).wait_for()
    t.get_by_role("button", name="Products", exact=True).click()
    t.get_by_placeholder("Search by name or code").fill("23843")
    t.get_by_text("Credits equal or exceed sales.", exact=False).wait_for()
    t.get_by_placeholder("Search by name or code").fill("")
    t.get_by_role("checkbox").check()
    with t.expect_download() as saved:
        t.get_by_text("Export watchlist").click()
    assert "Net GBP" in saved.value.path().read_text(encoding="utf8").splitlines()[0]
    t.get_by_role("button", name="Overview", exact=True).click()
    t.get_by_label("Market", exact=True).select_option(label="France")
    t.get_by_text("100.0%", exact=True).first.wait_for()
    t.get_by_label("Trend metric").select_option(value="aov")
    print("Chrome workflows passed")
    b.close()
