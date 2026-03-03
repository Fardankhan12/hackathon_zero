import json
import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch_persistent_context(
        ".whatsapp_session",
        headless=False,
        viewport={"width": 1280, "height": 900},
        ignore_https_errors=True,
    )
    page = browser.pages[0] if browser.pages else browser.new_page()
    page.goto("https://web.whatsapp.com")
    print("Waiting 15 seconds for WhatsApp to load...")
    time.sleep(15)
    
    # Get HTML of the sidebar
    html = page.evaluate("document.querySelector('#pane-side') ? document.querySelector('#pane-side').innerHTML : 'Not found'")
    with open("whatsapp_sidebar.html", "w", encoding="utf-8") as f:
        f.write(html)
        
    print(f"Saved {len(html)} bytes of DOM")
    browser.close()
