"""Use CSS viewport and pixel ratio equivalents of desktop zoom in a headless browser."""

import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path(__file__).parent / "evidence"
cache = Path(os.environ["RR_CACHE"])
records = [json.loads((cache / f"{n}.json").read_text())["data"] for n in [0, 1]]
results = []
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("RR_BROWSER"), args=["--no-sandbox"]
    )
    for w, h in [
        (1280, 720),
        (1366, 768),
        (1440, 900),
        (1536, 864),
        (1920, 1080),
        (2560, 1440),
    ]:
        for z in [0.8, 1, 1.25, 1.5]:
            size = {"width": round(w / z), "height": round(h / z)}
            p = b.new_page(viewport=size, device_scale_factor=z)
            p.set_default_timeout(4000)
            p.route(
                "**/api/research/**",
                lambda r: r.fulfill(json=records[int("picks" in r.request.url)]),
            )
            p.goto(os.environ["RR_URL"])
            p.locator(".pick").first.wait_for()
            p.evaluate("document.fonts.ready")
            p.wait_for_timeout(100)
            issues = p.evaluate("""()=>{
          const faults=[]
          if(document.documentElement.scrollWidth>innerWidth+1) faults.push('document overflow')
          for(const el of document.querySelectorAll('header button,.hero button,article button,.sidecard button,nav button,.select')){
            const r=el.getBoundingClientRect()
            if(!r.width||getComputedStyle(el).visibility==='hidden')continue
            if(r.x< -1||r.right>innerWidth+1)faults.push(el.className+' out of bounds')
            if(r.y>0&&r.bottom<innerHeight&&!el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)))faults.push(el.className+' blocked')
          }
          return faults
        }""")
            if size["width"] < 1024:
                for label in ["Close navigation", "Close menu"]:
                    p.get_by_role("button", name="Open navigation").click()
                    p.get_by_role("button", name=label, exact=True).click()
                    p.wait_for_timeout(220)
            if w == 1280 and z == 1.5:
                p.screenshot(path=str(out / "compact.png"))
            p.locator("article h3 button").first.click()
            p.get_by_role("button", name="Ask AI", exact=True).click()
            if not p.evaluate(
                """()=>{const v=document.querySelector('.readerContent'),d=document.querySelector('dialog').getBoundingClientRect();return d.y>=-1&&d.bottom<=innerHeight+1&&v.clientHeight>75&&v.scrollWidth<=v.clientWidth+1}"""
            ):
                issues.append("reader bounds")
            p.keyboard.press("Escape")
            assert not p.locator("dialog").count()
            results.append(
                dict(display=f"{w}x{h}", zoom=z, width=size["width"], issues=issues)
            )
            print(w, z, issues, flush=True)
            p.close()
    b.close()
(out / "layouts.json").write_text(json.dumps(results, indent=2))
assert not any(x["issues"] for x in results)
