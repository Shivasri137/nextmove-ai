"""Optional Playwright smoke against a running *local* dev server.
Requires pip install playwright; python -m playwright install chromium.
Never point this test at a live credential-configured instance: synthetic only.
"""
from playwright.sync_api import sync_playwright,expect
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":1440,"height":900})
    errors=[]
    page.on("pageerror",lambda exc:errors.append(str(exc)))
    page.goto("http://127.0.0.1:8000",wait_until="networkidle")
    page.locator("#demo").click()
    expect(page.locator("#sample-banner")).to_contain_text("SYNTHETIC WALKTHROUGH")
    expect(page.locator("#job-list")).to_contain_text("Junior Python Backend Engineer")
    page.locator("#sim-budget").fill("25000")
    page.locator("#sim-hours").fill("5")
    page.locator("#sim-saturday").select_option("true")
    page.locator("#simulation-form button[type=submit]").click()
    expect(page.locator("#scenario-results")).to_contain_text("Compatible on stated constraints")
    page.locator(".nav[data-page=chat]").click()
    page.locator("#question").fill("What are the Accelerator fees?")
    page.locator("#chat-form button[type=submit]").click()
    expect(page.locator("#chat-messages")).to_contain_text("20,060")
    page.locator(".nav[data-page=insights]").click()
    expect(page.locator("#metrics")).to_contain_text("Responses")
    page.locator(".nav[data-page=quality]").click()
    expect(page.locator("#quality-summary")).to_contain_text("32/32")
    page.screenshot(path="nextmove_desktop_smoke.png",full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.locator(".nav[data-page=studio]").click()
    expect(page.locator("#sample-banner")).to_be_visible()
    page.screenshot(path="nextmove_mobile_smoke.png",full_page=True)
    assert not errors,errors
    browser.close()
    print("Browser smoke passed")
