"""截参数区：折叠态 + 展开「发送设置」态。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from patchright.sync_api import sync_playwright

with sync_playwright() as pw:
    ctx = pw.chromium.launch_persistent_context(
        str(ROOT / ".shot-profile"), channel="chrome", headless=True,
        viewport={"width": 1440, "height": 1000},
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("http://127.0.0.1:8765/", wait_until="load", timeout=30000)
    page.wait_for_timeout(2500)
    page.locator("#params").screenshot(path=str(ROOT / "logs" / "panel-params.png"))
    page.locator("#params details").first.locator("summary").click()
    page.wait_for_timeout(600)
    page.locator("#params").screenshot(path=str(ROOT / "logs" / "panel-params-open.png"))
    print("ok")
    ctx.close()
