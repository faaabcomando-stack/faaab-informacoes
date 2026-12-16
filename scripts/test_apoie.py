import json, subprocess, time
from playwright.sync_api import sync_playwright
proc=subprocess.Popen(["python","-m","http.server","8767","--bind","127.0.0.1"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    with sync_playwright() as w:
        browser=w.chromium.launch(headless=True)
        for width,height in [(1440,900),(768,1024),(390,844),(320,720)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            # Synthetic finance response strictly for the test; never published as real contributions.
            page.route("**/portal/public-finance",lambda route:route.fulfill(status=200,content_type="application/json",headers={"Access-Control-Allow-Origin":"*"},body=json.dumps({"goal":6000,"received":3200,"spent":1000,"balance":2200,"pix":"","beneficiary":"","updated":None,"ranking":[{"position":1,"alias":"Apoiador de teste","level":10}]})))
            page.goto("http://127.0.0.1:8767/apoie.html",wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('#ranking-rows').children.length===1")
            assert page.locator("#fund-data").is_visible()
            assert not page.locator("#pix-data").is_visible()
            assert page.locator("#memory-board button").count()==16
            assert page.locator("#route-board button").count()==9
            page.locator("#memory-board button").first.click()
            assert page.locator("#memory-board button").first.inner_text()!="?"
            page.locator("#memory-reset").click()
            assert page.locator("#memory-board button").first.inner_text()=="?"
            page.locator("#route-board button:enabled").first.click()
            assert "1 movimentos" in page.locator("#route-status").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),f"overflow {width}"
            assert not errors,errors
            page.screenshot(path=f"apoie-{width}.png",full_page=True)
            print("SUPPORT_UI_OK",width)
            page.close()
        browser.close()
finally:
    proc.terminate()
