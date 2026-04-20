"""Screenshot all pages of the dashboard for review."""
from playwright.sync_api import sync_playwright
import time

URL = "http://localhost:8000"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})

    # Page: Home
    page.goto(URL)
    page.wait_for_load_state("networkidle")
    time.sleep(2)
    page.screenshot(path="/tmp/ui_home.png", full_page=True)
    print("Screenshot: home")

    # Page: Scraping
    page.click("text=Scraping")
    time.sleep(1)
    page.screenshot(path="/tmp/ui_scrape.png", full_page=True)
    print("Screenshot: scrape")

    # Page: Resultats
    page.click("text=Resultats")
    time.sleep(1)
    page.screenshot(path="/tmp/ui_results.png", full_page=True)
    print("Screenshot: results")

    # Page: Nationalites
    page.click("text=Nationalites")
    time.sleep(2)
    page.screenshot(path="/tmp/ui_nationalities.png", full_page=True)
    print("Screenshot: nationalities")

    # Page: Exports
    page.click("text=Exports")
    time.sleep(1)
    page.screenshot(path="/tmp/ui_exports.png", full_page=True)
    print("Screenshot: exports")

    browser.close()
    print("Done")
