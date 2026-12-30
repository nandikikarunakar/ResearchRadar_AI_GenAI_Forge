"""Exercise the production dashboard with a disposable local account and live arXiv."""

import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

base = os.getenv("RR_URL", "http://127.0.0.1:8000")
assert urlsplit(base).hostname == "127.0.0.1"
out = Path(__file__).parent / "evidence"
user = "reader_" + secrets.token_hex(4)
password = secrets.token_urlsafe(18)
checks = []


def ok(desc):
    checks.append(desc)
    print("PASS", desc, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("RR_BROWSER"), args=["--no-sandbox"]
    )
    p = b.new_context(
        viewport={"width": 1280, "height": 640}, device_scale_factor=1.5
    ).new_page()
    p.set_default_timeout(8000)
    faults = []
    p.on("pageerror", lambda e: faults.append(str(e)))
    p.on("response", lambda r: faults.append(r.status) if r.status >= 400 else None)

    def button(label):
        return p.get_by_role("button", name=label, exact=True).first

    def click(n):
        button(n).click()

    def credentials():
        p.locator("input[name=username]").fill(user)
        p.locator("input[name=password]").fill(password)

    p.goto(base + "/?v=2.2")
    assert "2.2" in p.title()
    assert p.locator("header kbd,header .shortcut").count() == 0
    assert "Search" not in p.locator("header").inner_text()
    query = p.locator("form[role=search] input")
    query.click()
    expect(query).to_be_focused()
    click("Search")
    assert query.evaluate("e=>!e.validity.valid")
    p.keyboard.press("Escape")
    ok("Single search accepts focus and empty requests give feedback")
    p.locator("article h3").first.wait_for(timeout=50000)
    p.locator(".pick").first.wait_for(timeout=50000)
    info = p.request.get(base + "/api/research/latest").json()["items"][0]
    india = timezone(timedelta(hours=5, minutes=30))

    def local_day(row):
        return (
            datetime.fromisoformat(row["submitted_at"])
            .astimezone(india)
            .date()
            .isoformat()
        )

    day = info["published"]
    expect(p.locator("header .date")).to_contain_text("IST")
    click("Browse by submission date")
    expect(p.get_by_label("Time zone")).to_have_value("IST")
    click("Close calendar")
    click("Browse by submission date")
    p.locator("input[type=date]").fill(day)
    with p.expect_response(
        lambda r: "/api/research/latest?" in r.url and "day=" + day in r.url,
        timeout=47000,
    ) as dated:
        click("Show papers")
    rows = dated.value.json()["items"]
    assert rows and all(local_day(row) == day for row in rows)
    expect(p.locator("article h3").first).to_have_text(rows[0]["title"])
    assert "zone=IST" in dated.value.url
    ok("Live Indian submission dates and paper titles match")
    click("Browse by submission date")
    p.get_by_label("Time zone").select_option("UTC")
    p.locator("input[type=date]").fill(day)
    with p.expect_response(
        lambda r: "/api/research/latest?" in r.url and "zone=UTC" in r.url,
        timeout=47000,
    ) as utc:
        click("Show papers")
    rows = utc.value.json()["items"]
    assert rows and all(r["published"] == day for r in rows)
    expect(p.locator("header .date")).to_contain_text("UTC")
    p.reload()
    expect(p.locator("header .date")).to_contain_text("UTC")
    click("Browse by submission date")
    expect(p.get_by_label("Time zone")).to_have_value("UTC")
    p.get_by_label("Time zone").select_option("IST")
    p.locator("input[type=date]").fill(day)
    click("Show papers")
    expect(p.locator("header .date")).to_contain_text("IST")
    ok("UTC day selection, reload and switch back to IST")
    query.fill("Machine Learning")
    with p.expect_response(
        lambda r: "/api/research/search?" in r.url, timeout=47000
    ) as dated:
        click("Search")
    assert parse_qs(urlsplit(dated.value.url).query)["day"] == [day]
    rows = dated.value.json()["items"]
    assert all(local_day(row) == day for row in rows)
    assert "day=" + day in p.url
    p.reload()
    button("Clear submission date").wait_for()
    click("Browse by submission date")
    click("Clear date")
    expect(button("Clear submission date")).to_have_count(0)
    click("Clear search")
    p.locator("article h3").first.wait_for()
    click("Browse by submission date")
    p.locator("input[type=date]").fill(day)
    click("Show papers")
    click("Clear submission date")
    ok("Date filter combines with a keyword, persists and clears both ways")
    click("Sign in")
    expect(p.locator(".version")).to_have_count(0)
    click("Create account")
    credentials()
    click("Create account")
    click("I saved the code")
    button("My account").wait_for()
    p.locator("article .save").first.click()
    expect(p.locator("nav .counter")).to_have_text("1")
    ok("Account registration and first saved paper")
    other = p.context.new_page()
    other.goto(base)
    other.locator(".profileTrigger").wait_for()
    click("My account")
    expect(p.locator(".allowance")).to_contain_text("5:30 AM IST (00:00 UTC)")
    assert p.locator(".profileIdentity span").count() == 1
    ok("Profile displays one username and the true reset instant in both zones")
    click("Edit profile")
    field = p.get_by_label("Display name")
    field.fill("  ")
    expect(button("Save changes")).to_be_disabled()
    click("Cancel")
    click("Edit profile")
    field.fill("Sample Scholar")
    p.once("dialog", lambda d: d.dismiss())
    p.keyboard.press("Escape")
    expect(field).to_have_value("Sample Scholar")
    p.route("**/api/auth/profile", lambda r: r.abort("internetdisconnected"), times=1)
    click("Save changes")
    p.locator("dialog .formError").wait_for()
    expect(field).to_have_value("Sample Scholar")
    click("Save changes")
    expect(p.locator(".profileSuccess")).to_have_text("Profile saved")
    expect(other.locator("header .avatar")).to_have_text("SS")
    other.close()
    ok(
        "Profile validation, cancel, discard prompt, connection failure, retry and second tab"
    )
    p.locator(".profilePapers").click()
    p.locator(".collection").wait_for()
    expect(p.locator("article")).to_have_count(1)
    p.reload()
    expect(p.locator("header .avatar")).to_have_text("SS")
    p.locator("header .avatar").click()
    expect(p.locator("#accountTitle")).to_have_text("Sample Scholar")
    expect(p.locator(".profilePapers .counter")).to_have_text("1")
    ok(
        "Clickable SS initials, real saved count, Saved Research shortcut and refreshed profile"
    )
    click("Sign out")
    click("Sign in")
    credentials()
    p.locator("dialog form .primary").click()
    expect(p.locator("header .avatar")).to_have_text("SS")
    ok("Display name and initials retained on sign-in")
    p.locator("nav button").first.click()
    for w, h in [(1920, 960), (390, 844), (320, 568), (844, 390)]:
        p.set_viewport_size({"width": w, "height": h})
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        click("My account")
        expect(p.locator("#accountTitle")).to_have_text("Sample Scholar")
        assert p.locator("dialog").evaluate("d=>d.scrollWidth<=d.clientWidth+1")
        click("Edit profile")
        click("Cancel")
        click("Close account")
        click("Browse by submission date")
        click("Close calendar")
        query.click()
        expect(query).to_be_focused()
        ok(f"Account, edit, calendar and search at {w} by {h}")
    click("My account")
    click("Edit profile")
    field.fill("River Patel")
    field.press("Enter")
    expect(p.locator(".profileSuccess")).to_be_visible()
    click("Close account")
    expect(p.locator("header .avatar")).to_have_text("RP")
    click("My account")
    click("Sign out")
    button("Sign in").wait_for()
    assert not faults, faults
    ok(
        "Changed initials again with Enter and confirmed sign out without unexpected HTTP or page errors"
    )
    b.close()
(out / "header.json").write_text(json.dumps(checks, indent=2))
