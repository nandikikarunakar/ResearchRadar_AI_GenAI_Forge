"""Exercise recovery controls via isolated browser faults and captured arXiv feeds."""

import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

target = os.environ["RR_URL"]
cache = Path(os.environ["RR_CACHE"])
records = [json.loads((cache / f"{i}.json").read_text())["data"] for i in [0, 1]]
results = []
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("RR_BROWSER"), args=["--no-sandbox"]
    )
    p = b.new_page()
    p.set_default_timeout(6000)

    def click(name):
        p.get_by_role("button", name=name, exact=True).first.click()

    def feed(r):
        r.fulfill(json=records[int("picks" in r.request.url)])

    def outage(r):
        r.abort("internetdisconnected")

    p.route("**/api/research/**", feed)
    p.route("**/api/auth/me", outage, times=1)
    p.goto(target)
    click("Retry")
    p.locator("article").first.wait_for()
    results.append("Session retry")
    p.route("**/api/research/picks", outage, times=1)
    p.reload()
    click("Retry")
    p.locator(".pick").first.wait_for()
    results.append("Picks retry")
    p.get_by_label("Sort by submission date").select_option("oldest")
    p.locator(".topic").first.click()
    assert p.get_by_label("Sort by submission date").input_value() == "newest"
    results.append("Global topic resets sorting")
    p.route("**/api/research/search**", outage, times=1)
    p.locator("form[role=search] input").fill("Retry a search")
    click("Search")
    p.locator("#results .notice").wait_for()
    click("Search")
    p.locator("article").first.wait_for()
    results.append("Identical search after interruption")
    p.locator("article h3 button").first.click()
    p.locator("dialog .save").click()
    p.locator("dialog .save[aria-pressed=true]").wait_for()
    p.locator("dialog .save").click()
    p.locator("dialog .save[aria-pressed=false]").wait_for()
    click("Close reader")
    results.append("Reader bookmark toggle")
    p.route("**/api/research/latest", outage, times=1)
    p.goto(target)
    p.reload()
    p.locator(".sidecard .notice button").first.click()
    p.locator(".topic").first.wait_for()
    results.append("Trending topics retry")
    p.locator("nav button").nth(1).click()
    p.locator(".collection").wait_for()
    assert p.get_by_role("button", name="Sign in", exact=True).count() == 1
    assert p.locator(".sidecol,header .date").count() == 0
    click("Sign in")
    click("Close account")
    results.append("Single header sign-in on Saved Research")
    p.route(
        "**/api/auth/me",
        lambda r: r.fulfill(json={"hosted": True, "user": None}),
        times=1,
    )
    p.goto(target + "#view=about")
    p.reload()
    p.locator("nav button").nth(0).click()
    p.locator("article .primary").first.click()
    p.locator("dialog .notice button").click()
    p.locator("dialog.account").wait_for()
    click("Close account")
    results.append("Hosted guest login from reader UI")
    for button in ["Reload page", "Return to discovery"]:
        p.goto(target + "#field=ai")
        p.locator("article").first.wait_for()
        p.evaluate(
            "()=>{Date.prototype.toLocaleDateString=()=>{throw new Error('test render failure')}}"
        )
        p.locator("nav button").nth(8).click()
        with p.expect_navigation():
            click(button)
        if button == "Return to discovery":
            assert "#" not in p.url
        p.locator("form[role=search]").wait_for()
        results.append(button)
    b.close()
print(results)
(Path(__file__).parent / "evidence" / "recovery.json").write_text(
    json.dumps(results, indent=2)
)
