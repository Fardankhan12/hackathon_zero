# watchers/gmail_watcher.py - Gmail inbox monitor for the AI Employee
#
# Usage:
#   python watchers/gmail_watcher.py           # Continuous monitoring
#   python watchers/gmail_watcher.py --once    # Single check
#   python watchers/gmail_watcher.py --auth    # First-time OAuth setup
#
# Prerequisites:
#   pip install google-auth-oauthlib google-api-python-client
#   Download credentials.json from Google Cloud Console

import os
import sys
import json
import logging
import argparse
import time
from pathlib import Path
from datetime import datetime
from base64 import urlsafe_b64decode

# Add parent dir to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("GmailWatcher")

# Google API imports
try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    GMAIL_AVAILABLE = True
except ImportError:
    GMAIL_AVAILABLE = False
    logger.warning(
        "Google API packages not installed. Run:\n"
        "  pip install google-auth-oauthlib google-api-python-client"
    )

# Gmail API scopes
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class GmailWatcher:
    """Monitors Gmail for unread important emails and creates action files."""

    def __init__(self, vault_path: str, credentials_path: str = "credentials.json",
                 token_path: str = "token.json", check_interval: int = 120):
        self.vault = Path(vault_path)
        self.needs_action = self.vault / "Needs_Action"
        self.logs = self.vault / "Logs"
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.logs.mkdir(parents=True, exist_ok=True)

        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path)
        self.check_interval = check_interval

        # Track processed message IDs to avoid duplicates
        self.processed_ids_file = self.vault / ".gmail_processed_ids.json"
        self.processed_ids = self._load_processed_ids()

        self.service = None

    def _load_processed_ids(self) -> set:
        """Load previously processed message IDs."""
        if self.processed_ids_file.exists():
            try:
                data = json.loads(self.processed_ids_file.read_text(encoding="utf-8"))
                return set(data)
            except Exception:
                return set()
        return set()

    def _save_processed_ids(self):
        """Save processed message IDs to disk."""
        # Keep only last 1000 IDs to prevent file bloat
        ids_list = list(self.processed_ids)[-1000:]
        self.processed_ids_file.write_text(
            json.dumps(ids_list), encoding="utf-8"
        )

    def authenticate(self):
        """Authenticate with Gmail API using OAuth2."""
        if not GMAIL_AVAILABLE:
            logger.error("Google API packages not installed.")
            return False

        creds = None

        # Load existing token
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)

        # Refresh or create new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired token...")
                creds.refresh(Request())
            else:
                if not self.credentials_path.exists():
                    logger.error(
                        f"credentials.json not found at {self.credentials_path}\n"
                        "Download it from Google Cloud Console:\n"
                        "  1. Go to https://console.cloud.google.com/\n"
                        "  2. Create project -> Enable Gmail API\n"
                        "  3. Create OAuth2 credentials (Desktop App)\n"
                        "  4. Download credentials.json to project root"
                    )
                    return False

                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_path), SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Save token for future use
            self.token_path.write_text(creds.to_json(), encoding="utf-8")
            logger.info(f"Token saved to {self.token_path}")

        self.service = build("gmail", "v1", credentials=creds)
        logger.info("[OK] Gmail API authenticated successfully")
        return True

    def check_for_updates(self) -> list:
        """Check for unread important emails."""
        if not self.service:
            if not self.authenticate():
                return []

        try:
            results = self.service.users().messages().list(
                userId="me",
                q="is:unread newer_than:1d",
                maxResults=10,
            ).execute()

            messages = results.get("messages", [])
            new_messages = [
                m for m in messages if m["id"] not in self.processed_ids
            ]

            if new_messages:
                logger.info(f"Found {len(new_messages)} new important emails")
            return new_messages

        except Exception as e:
            logger.error(f"Gmail API error: {e}")
            return []

    def create_action_file(self, message: dict) -> Path:
        """Create an action file in Needs_Action/ for a Gmail message."""
        msg_id = message["id"]

        try:
            # Fetch full message
            msg = self.service.users().messages().get(
                userId="me", id=msg_id, format="full"
            ).execute()

            # Extract headers
            headers = {}
            for h in msg.get("payload", {}).get("headers", []):
                headers[h["name"].lower()] = h["value"]

            sender = headers.get("from", "Unknown")
            subject = headers.get("subject", "No Subject")
            date = headers.get("date", "")
            snippet = msg.get("snippet", "")

            # Determine priority based on keywords
            priority = "medium"
            high_keywords = ["urgent", "asap", "invoice", "payment", "deadline", "important"]
            if any(kw in subject.lower() or kw in snippet.lower() for kw in high_keywords):
                priority = "high"

            now = datetime.now()
            content = f"""---
type: email
from: {sender}
subject: {subject}
received: {now.isoformat()}
gmail_date: {date}
gmail_id: {msg_id}
priority: {priority}
status: pending
---

## Email Content
{snippet}

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
"""
            # Write action file
            safe_subject = "".join(c if c.isalnum() or c in " -_" else "" for c in subject)[:50]
            filename = f"EMAIL_{safe_subject.strip()}_{msg_id[:8]}.md"
            filepath = self.needs_action / filename
            filepath.write_text(content, encoding="utf-8")

            # Track as processed
            self.processed_ids.add(msg_id)
            self._save_processed_ids()

            # Log the event
            self._log_event("email_detected", {
                "gmail_id": msg_id,
                "from": sender,
                "subject": subject,
                "priority": priority,
                "action_file": filename,
            })

            logger.info(f"  [OK] {filename} - from: {sender}")
            return filepath

        except Exception as e:
            logger.error(f"Error processing message {msg_id}: {e}")
            return None

    def _log_event(self, action_type: str, details: dict):
        """Log an event to the audit log."""
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "gmail_watcher",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def run_once(self):
        """Check Gmail once."""
        messages = self.check_for_updates()
        for msg in messages:
            self.create_action_file(msg)
        if not messages:
            logger.info("No new emails found.")

    def run_continuous(self):
        """Continuously monitor Gmail."""
        logger.info(f"[LOOP] Monitoring every {self.check_interval}s - Ctrl+C to stop")
        try:
            while True:
                self.run_once()
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            logger.info("[STOP] Gmail Watcher stopped by user.")


# ──────────────────────────────────
#  Entry Point
# ──────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - Gmail Watcher")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    parser.add_argument("--auth", action="store_true", help="Run OAuth setup only")
    parser.add_argument("--interval", type=int, default=120, help="Check interval in seconds")
    args = parser.parse_args()

    vault_path = os.getenv("VAULT_PATH", str(Path(__file__).parent.parent / "AI_Employee_Vault"))

    print(f"\n{'='*60}")
    print(f"  AI Employee - Gmail Watcher")
    print(f"  Vault: {vault_path}")
    print(f"{'='*60}\n")

    watcher = GmailWatcher(
        vault_path=vault_path,
        check_interval=args.interval,
    )

    if args.auth:
        watcher.authenticate()
    elif args.once:
        if watcher.authenticate():
            watcher.run_once()
    else:
        if watcher.authenticate():
            watcher.run_continuous()
