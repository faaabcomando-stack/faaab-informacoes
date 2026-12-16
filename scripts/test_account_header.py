import json
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright
import subprocess, time
p=subprocess.Popen(["python","-m","http.server","8765","--bind","127.0.0.1"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    with sync_playwright() as w:
        browser=w.chromium.launch(headless=True)
        for width,height in [(1440,900),(1024,768),(390,844),(320,720)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            page.route("https://cdn.discordapp.com/**",lambda r:r.fulfill(status=200,content_type="image/svg+xml",body='<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><circle cx="32" cy="32" r="32" fill="#5865f2"/></svg>'))
            page.goto("http://127.0.0.1:8765/index.html",wait_until="domcontentloaded")
            link=page.locator("[data-account-header]")
            assert link.is_visible()
            assert page.locator(".campaign-circle").count()==5
            assert link.get_attribute("href")=="https://faaab-bot.go.altare.global/portal"
            assert page.locator("#main-menu a").count()==5
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),f"overflow {width}"
            profile={"name":"Teste","avatar":"https://cdn.discordapp.com/embed/avatars/0.png","until":int(time.time()*1000)+3600000}
            page.goto("http://127.0.0.1:8765/index.html#conta="+quote(json.dumps(profile)),wait_until="domcontentloaded")
            page.reload(wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('[data-account-header]').dataset.profile==='yes'")
            page.wait_for_function("!document.querySelector('.account-circle img').hidden")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),f"profile overflow {width}"
            if width<=760:
                page.locator("[data-menu-toggle]").click()
                assert page.locator("#main-menu").is_visible()
                page.locator("[data-menu-toggle]").click()
            page.screenshot(path=f"account-header-{width}.png")
            page.goto("http://127.0.0.1:8765/index.html#sair-conta")
            page.reload(wait_until="domcontentloaded")
            assert link.get_attribute("data-profile") is None
            print("HEADER_OK",width)
            page.close()
        browser.close()
finally:
    p.terminate()
