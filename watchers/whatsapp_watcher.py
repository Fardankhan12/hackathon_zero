# watchers/whatsapp_watcher.py - WhatsApp message monitor for the AI Employee
#
# Usage:
#   python watchers/whatsapp_watcher.py           # Continuous monitoring
#   python watchers/whatsapp_watcher.py --once    # Single check
#   python watchers/whatsapp_watcher.py --login   # First-time QR login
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
logger = logging.getLogger("WhatsAppWatcher")

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    logger.warning("Playwright not installed. Run: pip install playwright && playwright install chromium")


class WhatsAppWatcher:
    """Monitors WhatsApp Web for business-critical messages using Playwright."""

    def __init__(self, vault_path: str, session_path: str = ".whatsapp_session",
                 check_interval: int = 30):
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
            "urgent", "asap", "invoice", "payment", "help",
            "pricing", "quote", "project", "deadline", "budget",
            "proposal", "meeting", "call", "important",
        ]

        # Track processed messages
        self.processed_file = self.vault / ".whatsapp_processed.json"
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
        """Open browser for WhatsApp Web QR code login."""
        if not PLAYWRIGHT_AVAILABLE:
            logger.error("Playwright not installed.")
            return

        logger.info("Opening browser for WhatsApp Web login...")
        logger.info("Please scan the QR code with your phone, then wait for chats to load.")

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
            page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            """)
            page.goto("https://web.whatsapp.com", timeout=120000, wait_until="domcontentloaded")

            try:
                # Wait for chat list to appear (meaning login is complete)
                page.wait_for_selector('[data-testid="chat-list"]', timeout=300000)
                logger.info("[OK] WhatsApp login successful! Session saved.")
                time.sleep(3)
            except Exception:
                logger.info("Login timed out or browser was closed.")
            finally:
                browser.close()

    def check_for_updates(self) -> list:
        """Check WhatsApp Web for unread messages with business keywords."""
        if not PLAYWRIGHT_AVAILABLE:
            return []

        messages = []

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
                page.goto("https://web.whatsapp.com", timeout=120000, wait_until="domcontentloaded")

                # Wait for chat list (can take a while to load messages)
                page.wait_for_selector('[aria-label="Chat list"]', timeout=120000)
                time.sleep(5)

                # Find chat items (not just unread, to be safe)
                chats = page.query_selector_all('[aria-label="Chat list"] [role="row"]')

                for chat in chats[:15]:
                    try:
                        # Extract all text from the chat row
                        text = chat.inner_text()
                        if not text or len(text) < 5:
                            continue
                            
                        # Parse sender and message from the text block
                        # Format is typically "Name\nTime\nMessage"
                        lines = [line.strip() for line in text.split("\n") if line.strip()]
                        
                        sender = lines[0] if lines else "Unknown"
                        msg_text = " ".join(lines[1:]) if len(lines) > 1 else text
                        
                        msg_id = str(hash(sender + msg_text[:50]))

                        if msg_id in self.processed:
                            continue

                        text_lower = text.lower()
                        matched_keywords = [
                            kw for kw in self.keywords if kw in text_lower
                        ]

                        # Only process if keywords matched
                        if matched_keywords:
                            messages.append({
                                "sender": sender,
                                "text": msg_text[:500],
                                "keywords": matched_keywords,
                                "id": msg_id,
                                "timestamp": datetime.now().isoformat(),
                            })
                    except Exception as e:
                        logger.debug(f"Row extraction error: {e}")
                        continue

                browser.close()

        except Exception as e:
            logger.error(f"WhatsApp check error: {e}")

        if messages:
            logger.info(f"Found {len(messages)} new WhatsApp messages with keywords")
        return messages

    def create_action_file(self, message: dict) -> Path:
        """Create action file for a WhatsApp message."""
        now = datetime.now()
        sender = message.get("sender", "Unknown")
        keywords = message.get("keywords", [])
        text = message.get("text", "")

        priority = "high" if any(kw in keywords for kw in [
            "urgent", "asap", "payment", "invoice"
        ]) else "medium"

        # Make a safe filename from sender
        safe_sender = "".join(c if c.isalnum() or c in " -_" else "" for c in sender)[:30]

        content = f"""---
type: whatsapp_message
from: {sender}
received: {now.isoformat()}
priority: {priority}
keywords: {', '.join(keywords)}
status: pending
---

## WhatsApp Message
{text[:500]}

## Matched Keywords
{', '.join(keywords)}

## Suggested Actions
- [ ] Reply to message
- [ ] Create invoice/document if needed
- [ ] Flag for human response if sensitive
"""
        filename = f"WHATSAPP_{safe_sender.strip()}_{now.strftime('%Y%m%d_%H%M%S')}.md"
        filepath = self.needs_action / filename
        filepath.write_text(content, encoding="utf-8")

        self.processed.add(message["id"])
        self._save_processed()

        self._log_event("whatsapp_message_detected", {
            "sender": sender,
            "keywords": keywords,
            "priority": priority,
            "file": filename,
        })

        logger.info(f"  [OK] {filename} - from: {sender}")
        return filepath

    def _log_event(self, action_type: str, details: dict):
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "whatsapp_watcher",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def run_once(self):
        messages = self.check_for_updates()
        for msg in messages:
            self.create_action_file(msg)
        if not messages:
            logger.info("No new WhatsApp messages with keywords.")

    def run_continuous(self):
        logger.info(f"[LOOP] Monitoring every {self.check_interval}s - Ctrl+C to stop")
        try:
            while True:
                self.run_once()
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            logger.info("[STOP]  WhatsApp Watcher stopped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - WhatsApp Watcher")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    parser.add_argument("--login", action="store_true", help="Open browser for QR login")
    parser.add_argument("--interval", type=int, default=30, help="Check interval seconds")
    args = parser.parse_args()

    vault_path = os.getenv("VAULT_PATH", str(Path(__file__).parent.parent / "AI_Employee_Vault"))

    print(f"\n{'='*60}")
    print(f"   AI Employee - WhatsApp Watcher")
    print(f"  Vault: {vault_path}")
    print(f"{'='*60}\n")

    watcher = WhatsAppWatcher(
        vault_path=vault_path,
        check_interval=args.interval,
    )

    if args.login:
        watcher.login()
    elif args.once:
        watcher.run_once()
    else:
        watcher.run_continuous()
