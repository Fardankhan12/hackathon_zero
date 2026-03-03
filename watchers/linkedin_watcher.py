# watchers/linkedin_watcher.py - LinkedIn notification monitor for the AI Employee
#
# Usage:
#   python watchers/linkedin_watcher.py           # Continuous monitoring
#   python watchers/linkedin_watcher.py --once    # Single check
#   python watchers/linkedin_watcher.py --login   # First-time login setup
#
# Prerequisites:
#   pip install playwright && playwright install chromium

import os
import sys
import json
import logging
import argparse
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("LinkedInWatcher")

# Playwright import
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    logger.warning(
        "Playwright not installed. Run:\n"
        "  pip install playwright && playwright install chromium"
    )


class LinkedInWatcher:
    """Monitors LinkedIn for notifications and messages using Playwright."""

    def __init__(self, vault_path: str, session_path: str = ".linkedin_session",
                 check_interval: int = 300):
        self.vault = Path(vault_path)
        self.needs_action = self.vault / "Needs_Action"
        self.logs = self.vault / "Logs"
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.logs.mkdir(parents=True, exist_ok=True)

        self.session_path = Path(session_path)
        self.session_path.mkdir(parents=True, exist_ok=True)
        self.check_interval = check_interval

        # Business keywords to watch for
        self.keywords = [
            "pricing", "quote", "project", "opportunity", "hire",
            "budget", "proposal", "interested", "services", "rates",
            "invoice", "payment", "urgent", "collaboration",
        ]

        # Track processed notifications
        self.processed_file = self.vault / ".linkedin_processed.json"
        self.processed = self._load_processed()

    def _load_processed(self) -> set:
        if self.processed_file.exists():
            try:
                return set(json.loads(self.processed_file.read_text(encoding="utf-8")))
            except Exception:
                return set()
        return set()

    def _save_processed(self):
        items = list(self.processed)[-500:]
        self.processed_file.write_text(json.dumps(items), encoding="utf-8")

    def login(self):
        """Open browser for manual LinkedIn login (saves session)."""
        if not PLAYWRIGHT_AVAILABLE:
            logger.error("Playwright not installed.")
            return

        logger.info("Opening browser for LinkedIn login...")
        logger.info("Please log in manually. Once you see the feed, session is saved.")

        with sync_playwright() as p:
            browser = p.chromium.launch_persistent_context(
                str(self.session_path),
                headless=False,
                viewport={"width": 1280, "height": 900},
                ignore_https_errors=True,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                ],
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            )
            page = browser.pages[0] if browser.pages else browser.new_page()

            # Remove webdriver property to avoid bot detection
            page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            """)

            page.goto("https://www.linkedin.com/login", timeout=120000, wait_until="domcontentloaded")

            # Wait for user to log in and close browser
            try:
                page.wait_for_url("**/feed/**", timeout=300000)  # 5 min timeout
                logger.info("[OK] Login successful! Session saved.")
                time.sleep(3)
            except Exception:
                logger.info("Login timed out or browser was closed.")
            finally:
                browser.close()

    def check_for_updates(self) -> list:
        """Check LinkedIn for new notifications."""
        if not PLAYWRIGHT_AVAILABLE:
            return []

        notifications = []

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    str(self.session_path),
                    headless=True,
                    viewport={"width": 1280, "height": 900},
                    ignore_https_errors=True,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox",
                    ],
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                )
                page = browser.pages[0] if browser.pages else browser.new_page()
                page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                """)

                # Check notifications page
                page.goto("https://www.linkedin.com/notifications/", timeout=60000)
                page.wait_for_load_state("domcontentloaded", timeout=30000)
                time.sleep(3)  # Extra wait for dynamic content

                # Get notification items
                items = page.query_selector_all(".nt-card")

                for item in items[:10]:  # Check latest 10
                    try:
                        text = item.inner_text()
                        item_id = hash(text[:100])  # Simple dedup

                        if str(item_id) in self.processed:
                            continue

                        # Check for business-relevant keywords
                        text_lower = text.lower()
                        matched_keywords = [
                            kw for kw in self.keywords if kw in text_lower
                        ]

                        if matched_keywords:
                            notifications.append({
                                "text": text[:500],
                                "keywords": matched_keywords,
                                "id": str(item_id),
                                "timestamp": datetime.now().isoformat(),
                            })
                    except Exception:
                        continue

                # Also check messages
                page.goto("https://www.linkedin.com/messaging/", timeout=60000)
                page.wait_for_load_state("domcontentloaded", timeout=30000)
                time.sleep(2)

                msg_items = page.query_selector_all(".msg-conversation-listitem")

                for msg in msg_items[:5]:
                    try:
                        text = msg.inner_text()
                        msg_id = hash(text[:100])

                        if str(msg_id) in self.processed:
                            continue

                        # Check if unread (has unread indicator)
                        is_unread = msg.query_selector(".msg-conversation-card__unread-count")
                        if is_unread:
                            notifications.append({
                                "text": text[:500],
                                "type": "message",
                                "keywords": ["message"],
                                "id": str(msg_id),
                                "timestamp": datetime.now().isoformat(),
                            })
                    except Exception:
                        continue

                browser.close()

        except Exception as e:
            logger.error(f"LinkedIn check error: {e}")

        if notifications:
            logger.info(f"Found {len(notifications)} new LinkedIn notifications")
        return notifications

    def create_action_file(self, notification: dict) -> Path:
        """Create an action file for a LinkedIn notification."""
        now = datetime.now()
        notif_type = notification.get("type", "notification")
        keywords = notification.get("keywords", [])
        text = notification.get("text", "")

        # Determine priority
        priority = "medium"
        if any(kw in keywords for kw in ["urgent", "payment", "invoice"]):
            priority = "high"

        content = f"""---
type: linkedin_{notif_type}
subtype: {notif_type}
keywords: {', '.join(keywords)}
received: {now.isoformat()}
priority: {priority}
status: pending
---

## LinkedIn {notif_type.title()}
{text[:500]}

## Matched Keywords
{', '.join(keywords)}

## Suggested Actions
- [ ] Review notification
- [ ] Reply if business-relevant
- [ ] Add contact to CRM if new lead
"""
        filename = f"LINKEDIN_{notif_type}_{now.strftime('%Y%m%d_%H%M%S')}.md"
        filepath = self.needs_action / filename
        filepath.write_text(content, encoding="utf-8")

        # Track as processed
        self.processed.add(notification["id"])
        self._save_processed()

        # Log event
        self._log_event("linkedin_notification", {
            "type": notif_type,
            "keywords": keywords,
            "file": filename,
        })

        logger.info(f"  [OK] {filename}")
        return filepath

    def _log_event(self, action_type: str, details: dict):
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "linkedin_watcher",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def run_once(self):
        notifications = self.check_for_updates()
        for notif in notifications:
            self.create_action_file(notif)
        if not notifications:
            logger.info("No new LinkedIn notifications.")

    def run_continuous(self):
        logger.info(f"[LOOP] Monitoring every {self.check_interval}s - Ctrl+C to stop")
        try:
            while True:
                self.run_once()
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            logger.info("[STOP]  LinkedIn Watcher stopped.")


# ──────────────────────────────────
#  Entry Point
# ──────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - LinkedIn Watcher")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    parser.add_argument("--login", action="store_true", help="Open browser for manual login")
    parser.add_argument("--interval", type=int, default=300, help="Check interval seconds")
    args = parser.parse_args()

    vault_path = os.getenv("VAULT_PATH", str(Path(__file__).parent.parent / "AI_Employee_Vault"))

    print(f"\n{'='*60}")
    print(f"   AI Employee - LinkedIn Watcher")
    print(f"  Vault: {vault_path}")
    print(f"{'='*60}\n")

    watcher = LinkedInWatcher(
        vault_path=vault_path,
        check_interval=args.interval,
    )

    if args.login:
        watcher.login()
    elif args.once:
        watcher.run_once()
    else:
        watcher.run_continuous()
