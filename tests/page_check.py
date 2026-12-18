# Open ../ChladniPlateAnimator.html in a headless browser, operate a few controls, open the
# information pane, and save screenshots beside this file. Reports any error of the page.
import os, pathlib, shutil
from playwright.sync_api import sync_playwright

# The Chrome program: the path in the environment variable CHROME_PATH, or the first of these names on the
# search path, or None for the browser that playwright installed.
BROWSER_NAMES = ["google-chrome", "chromium", "chromium-browser", "chrome"]
BROWSER = os.environ.get("CHROME_PATH") or next((shutil.which(n) for n in BROWSER_NAMES if shutil.which(n)), None)
here = pathlib.Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=BROWSER, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1280, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto((here.parent / "ChladniPlateAnimator.html").as_uri())
    pg.wait_for_timeout(1200)
    pg.screenshot(path=str(here / "page_check_main.png"))
    pg.click("#helpBtn")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(here / "page_check_pane_top.png"))
    pg.evaluate("document.querySelector('.helpBody').scrollTo(0, 1e6)")
    pg.wait_for_timeout(200)
    pg.screenshot(path=str(here / "page_check_pane_end.png"))
    print("pane open:", pg.evaluate("document.getElementById('helpPane').open"), "| links:", pg.evaluate("[...document.querySelectorAll('.helpBody a')].map(a => a.href)"))
    pg.click("#helpClose")
    print("pane open after Close:", pg.evaluate("document.getElementById('helpPane').open"))
    pg.select_option("#shapeSel", "ellipse"); pg.wait_for_timeout(700)
    pg.fill("#aspectNum", "0.9"); pg.press("#aspectNum", "Enter"); pg.wait_for_timeout(700)
    print("aspect ratio in the page state:", pg.evaluate("state.aspect"), "| semi-axes:", pg.evaluate("plateShape.semiAxes"))
    pg.click("#aspectNum"); pg.press("#aspectNum", "ArrowDown"); pg.wait_for_timeout(700)
    print("after one press of the down arrow:", pg.evaluate("state.aspect"))
    pg.select_option("#shapeSel", "polygon"); pg.wait_for_timeout(700)
    pg.fill("#sidesNum", "8"); pg.press("#sidesNum", "Enter"); pg.wait_for_timeout(700)
    print("sides:", pg.evaluate("state.sides"), "| corners:", pg.evaluate("plateShape.vertices.length"))
    print("page errors:", errors)
    b.close()
