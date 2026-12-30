"""Run against a disposable database only. Uses actual arXiv snapshots from live.py.
Provider output fixtures never enter the application bundle. No live AI billing here."""

import json
import os
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

cache = Path(os.environ.get("RR_CACHE", "live-data"))
folder = Path(__file__).parent / "evidence"
folder.mkdir(exist_ok=True)
data = [json.loads((cache / f"{i}.json").read_text()) for i in range(23)]
records = [r["data"] for r in data]
target = os.getenv("RR_URL", "http://127.0.0.1:8000")
result = {}


def ok(name, detail=True):
    result[name] = detail
    print("PASS", name, detail, flush=True)
    (folder / "browser.json").write_text(json.dumps(result, indent=2))


def research(route):
    url = urlsplit(route.request.url)
    args = {
        k: v[0]
        for k, v in parse_qs(url.query).items()
        if not (k == "sort" and v[0] == "newest" or k == "page" and v[0] == "1")
    }
    for entry in data:
        if {k: str(v) for k, v in entry["args"].items()} == args and url.path.endswith(
            "/" + entry["route"]
        ):
            return route.fulfill(json=entry["data"])
    if args.get("q") in [t["name"] for t in records[0]["topics"]]:
        return route.fulfill(json=records[0])
    if args.get("q") == "!!!":
        return route.continue_()
    raise AssertionError(args)


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("RR_BROWSER"), args=["--no-sandbox"]
    )
    p = browser.new_context(
        viewport={"width": 1366, "height": 768}, ignore_https_errors=True
    ).new_page()
    p.set_default_timeout(5500)
    p.context.route("**/api/research/**", research)
    errors = []
    requests = []
    bad = []
    console = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("request", lambda r: requests.append(urlsplit(r.url).path))
    p.on(
        "response",
        lambda r: (
            bad.append([urlsplit(r.url).path, r.status]) if r.status >= 400 else None
        ),
    )
    p.on(
        "console",
        lambda e: (
            console.append(e.text[:110])
            if e.type == "error" and not e.text.startswith("Failed to load resource")
            else None
        ),
    )

    def one(css):
        return p.locator(css).first

    def btn(label):
        return p.get_by_role("button", name=label, exact=True).first

    def click(label):
        btn(label).click()

    def nav(i):
        p.locator("nav button").nth(i).click()

    def search(q):
        one("form[role=search] input").fill(q)
        one("form[role=search] .primary").click()

    def title(i):
        expect(one("article h3")).to_have_text(records[i]["items"][0]["title"])

    def form(name, value):
        one("input[name=" + name + "]").fill(value)

    def dialog_close():
        click("Close reader")

    def snap(label):
        p.screenshot(path=str(folder / (label + ".png")))

    def login(name, password):
        click("Sign in")
        form("username", name)
        form("password", password)
        one("dialog form .primary").click()
        btn("My account").wait_for()

    def logout():
        click("My account")
        click("Sign out")
        btn("Sign in").wait_for()

    start = time.perf_counter()
    p.goto(target)
    one("form[role=search]").wait_for()
    shell = round((time.perf_counter() - start) * 1000, 1)
    title(0)
    one(".pick").wait_for()
    assert p.locator(".topic").count() == len(records[0]["topics"])
    ok("shell_ms", shell)
    snap("dashboard")
    assert p.locator("header .shortcut,header kbd,.browse").count() == 0
    expect(p.locator("form[role=search]")).to_have_count(1)
    assert p.evaluate(
        """()=>['ctrlKey','metaKey'].every(k=>window.dispatchEvent(new KeyboardEvent('keydown',{[k]:true,key:'k',cancelable:true})))"""
    )
    expect(one("form[role=search] input")).not_to_be_focused()
    ok("Single main search and no application shortcut")
    for i in range(2, 12):
        search(data[i]["args"]["q"])
        title(i)
    ok("ten searches")
    search("author: Ashish Vaswani")
    title(18)
    p.reload()
    title(18)
    click("Clear search")
    title(0)
    p.go_back()
    title(18)
    p.go_forward()
    title(0)
    ok("author, clear, refresh, Back, Forward")
    for i, k in enumerate([12, 13, 16, 17, 15, 14]):
        nav(i + 2)
        title(k)
        assert (
            p.locator("nav button").nth(i + 2).get_attribute("aria-current") == "page"
        )
    ok("six sidebar categories with no duplicate grid")
    nav(0)
    search("Machine Learning")
    title(3)
    p.get_by_label("Filter by category").select_option("ai")
    title(19)
    one(".filterTag").click()
    title(3)
    nav(5)
    title(17)
    p.get_by_label("Sort by submission date").select_option("oldest")
    title(21)
    p.get_by_label("Sort by submission date").select_option("newest")
    title(17)
    nav(0)
    title(0)
    click("Next")
    title(20)
    click("Previous")
    title(0)
    expect(btn("Previous")).to_be_disabled()
    ok("filter, sorting and pagination")
    nav(8)
    one(".about .primary").click()
    title(0)
    nav(1)
    one(".empty button").click()
    title(0)
    click("Search")
    title(0)
    for i, t in enumerate(records[0]["topics"]):
        p.locator(".topic").nth(i).click()
        expect(one(".sectionTitle h2")).to_contain_text(t["name"])
    nav(0)
    for i, item in enumerate(records[1]["items"]):
        p.locator(".pick").nth(i).click()
        expect(one("#paperTitle")).to_have_text(item["title"])
        p.keyboard.press("Escape")
    one("article .authors").click()
    expect(one(".readerContent p")).to_have_text(
        ", ".join(records[0]["items"][0]["authors"])
    )
    links = []
    p.context.on(
        "request",
        lambda r: (
            links.append(r.url) if r.url.startswith("https://arxiv.org/abs/") else None
        ),
    )
    for sel in ["dialog footer a", "article a"]:
        a = one(sel)
        assert (
            a.get_attribute("href") == records[0]["items"][0]["url"]
            and a.get_attribute("target") == "_blank"
        )
        with p.expect_popup() as new:
            a.click()
        popup = new.value
        assert a.get_attribute("href") in links
        popup.close()
        if "dialog" in sel:
            dialog_close()
    ok(
        "about, empty list, topic links, editor picks, authors, external link destinations"
    )
    search("xqzzneverfound1234zxy")
    one(".empty").wait_for()
    one(".empty button").click()
    search("!!!")
    one("#results .notice").wait_for()
    click("Clear search")
    # Delay the old search until a newer result is already displayed.
    delayed = []
    p.route("**/api/research/search**", lambda r: delayed.append(r), times=1)
    search("Robotics")
    one("#results .skeleton").wait_for()
    search("Machine Learning")
    title(3)
    delayed[0].fulfill(json=records[7])
    p.wait_for_timeout(100)
    title(3)
    p.route(
        "**/api/research/search**",
        lambda r: r.fulfill(json={"error": "invalid shape"}),
        times=1,
    )
    search("Robotics")
    one("#results .notice").wait_for()
    expect(one("#results .notice")).to_contain_text("incomplete")
    one("#results .notice button").click()
    title(7)
    p.route(
        "**/api/research/search**", lambda r: r.abort("internetdisconnected"), times=1
    )
    search("Machine Learning")
    one("#results .notice").wait_for()
    snap("offline-retry")
    one("#results .notice button").click()
    title(3)
    ok("no results, symbols, cancellation, malformed response, outage and retry")
    nav(0)
    title(0)
    one("article .save").click()
    expect(one(".counter")).to_have_text("1")
    p.reload()
    nav(1)
    title(0)
    one("article .save").click()
    one(".empty").wait_for()
    nav(0)
    title(0)
    one("article .save").click()
    ok("guest bookmarks survive reload and removal")
    click("Sign in")
    click("Close account")
    click("Sign in")
    click("Forgot password?")
    click("Back to sign in")
    click("Create account")
    username = "qa_" + secrets.token_hex(4)
    password = secrets.token_urlsafe(20)
    form("username", username)
    form("password", password)
    if one("input[name=invite]").count():
        form("invite", os.environ["REGISTRATION_CODE"])
    click("Create account")
    recovery = one("dialog code").inner_text()
    p.once("dialog", lambda d: d.dismiss())
    p.keyboard.press("Escape")
    assert one("dialog code").inner_text() == recovery
    click("I saved the code")
    btn("My account").wait_for()
    nav(1)
    p.locator(".collection button").filter(has_text="Copy").click()
    title(0)
    click("My account")
    one(".allowance").wait_for()
    click("Close account")
    logout()
    p.route("**/api/library", lambda r: r.abort("internetdisconnected"), times=1)
    login(username, password)
    one(".collection button").click()
    title(0)
    ok("account creation, code warning, copy, sign in, usage, sign out, library retry")
    nav(0)
    title(0)
    search("Artificial Intelligence")
    title(2)
    one("article h3 button").click()
    click("Understand")
    one("dialog .notice").wait_for()
    expect(one("dialog .notice")).to_contain_text("Gemini")
    dialog_close()
    ok("missing key feedback")
    calls = []

    def ai(r):
        endpoint = r.request.url.split("/")[-1]
        body = r.request.post_data_json
        calls.append((endpoint, body))
        if endpoint == "chat":
            return r.fulfill(json={"answer": "QA transport " + str(len(calls))})
        full = endpoint == "understand"
        obj = {
            k: "QA transport"
            for k in (
                [
                    "simple",
                    "problem",
                    "method",
                    "findings",
                    "applications",
                    "limitations",
                    "relevance",
                ]
                if full
                else ["sentence", "problem", "solution", "applications"]
            )
        }
        obj["takeaways" if full else "points"] = ["QA transport"] * 5
        obj["glossary" if full else "terminology"] = [
            {"term": "QA", "meaning": "transport only"}
        ]
        r.fulfill(json=obj)

    p.route("**/api/ai/**", ai)
    start = time.perf_counter()
    one("article .primary").click()
    one("dialog[open]").wait_for()
    ok("reader_open_ms", round((time.perf_counter() - start) * 1000, 1))
    click("Retry")
    expect(p.locator("dialog section")).to_have_count(9)
    click("Quick Summary")
    expect(p.locator("dialog section")).to_have_count(6)
    click("Ask AI")
    expect(btn("Send question")).to_be_disabled()
    chat = one(".chatForm input")
    chat.fill(" ")
    expect(btn("Send question")).to_be_disabled()
    for i in range(6):
        p.locator(".suggest button").nth(i).click()
        expect(p.locator(".assistant")).to_have_count(i + 1)
    for i, q in enumerate(
        [
            "What problem does this paper solve?",
            "How does the proposed method work?",
            "What are the limitations?",
            "Can I implement this as a B.Tech project?",
            "What are the limitations?",
            "x" * 1201,
        ]
    ):
        chat.fill(q)
        if i % 2:
            click("Send question")
        else:
            chat.press("Enter")
        expect(p.locator(".assistant")).to_have_count(7 + i)
    assert len(calls[-1][1]["history"]) == 12 and len(calls[-1][1]["question"]) == 1200
    assert all(x[1]["abstract"] == records[2]["items"][0]["abstract"] for x in calls)
    p.route(
        "**/api/ai/chat",
        lambda r: r.fulfill(status=503, json={"detail": "Test interruption"}),
        times=1,
    )
    chat.fill("Retry this")
    chat.press("Enter")
    btn("Retry").wait_for()
    chat.fill("Next draft")
    click("Retry")
    expect(p.locator(".assistant")).to_have_count(13)
    expect(chat).to_have_value("Next draft")
    dialog_close()
    one("article .primary").click()
    expect(p.locator("dialog section")).to_have_count(9)
    assert sum(k == "understand" for k, _ in calls) == 1
    click("Ask AI")
    expect(p.locator(".assistant")).to_have_count(13)
    dialog_close()
    nav(5)
    title(17)
    one("article .primary").click()
    expect(p.locator("dialog section")).to_have_count(9)
    click("Ask AI")
    expect(p.locator(".assistant")).to_have_count(0)
    assert calls[-1][1]["title"] == records[17]["items"][0]["title"]
    dialog_close()
    ok(
        "AI UI only, nine sections, six summary fields, prompts, histories, retry, isolation"
    )
    nav(0)
    search("Artificial Intelligence")
    title(2)
    one("article .save").evaluate("(x)=>{x.click();x.click()}")
    expect(one(".counter")).to_have_text("2")
    assert requests.count("/api/library/save") == 1
    one("article h3 button").click()
    note = one("#note")
    note.fill("A temporary note draft")
    click("Ask AI")
    click("Abstract")
    expect(note).to_have_value("A temporary note draft")
    p.once("dialog", lambda d: d.dismiss())
    p.keyboard.press("Escape")
    expect(note).to_be_visible()
    click("Save note")
    p.get_by_text("Note saved", exact=True).wait_for()
    snap("saved-note")
    dialog_close()
    p.reload()
    title(2)
    one("article h3 button").click()
    expect(note).to_have_value("A temporary note draft")
    for val in ["Edited note", "", "Final note"]:
        note.fill(val)
        click("Save note")
        p.get_by_text("Note saved", exact=True).wait_for()
    dialog_close()
    nav(1)
    with p.expect_download() as download:
        click("Export JSON")
    assert any(
        x["note"] == "Final note" for x in json.loads(download.value.path().read_text())
    )
    paper = p.locator("article").filter(has_text=records[2]["items"][0]["title"]).first
    paper.locator("h3 button").click()
    p.once("dialog", lambda d: d.accept())
    one("dialog .save").click()
    expect(note).to_have_count(0)
    dialog_close()
    expect(one(".counter")).to_have_text("1")
    ok("duplicate suppression, drafts, confirmation, edit, clear, export, removal")
    second = p.context.new_page()
    second.goto(target)
    second.get_by_role("button", name="My account").wait_for()
    logout()
    second.get_by_role("button", name="Sign in", exact=True).first.wait_for(
        timeout=5000
    )
    second.close()
    click("Sign in")
    click("Forgot password?")
    form("username", username)
    form("recovery", recovery)
    password = secrets.token_urlsafe(20)
    form("password", password)
    click("Reset password")
    assert one("dialog code").inner_text() != recovery
    click("I saved the code")
    btn("My account").wait_for()
    nav(1)
    title(0)
    ok("cross-tab logout, recovery, account persistence")
    assert not errors and not console, (errors, console)
    assert bad == [
        ["/api/research/search", 422],
        ["/api/ai/understand", 503],
        ["/api/ai/chat", 503],
    ], bad
    ok(
        "console and network",
        {"expected": bad, "unexpected": len(errors) + len(console)},
    )
    browser.close()
