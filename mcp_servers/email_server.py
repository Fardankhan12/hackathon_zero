# mcp_servers/email_server.py - Gmail Email MCP Server for the AI Employee
#
# A lightweight MCP-style server for email operations.
# Provides: send_email, draft_email, search_emails, get_email
#
# Usage:
#   python mcp_servers/email_server.py --send       # Send approved emails
#   python mcp_servers/email_server.py --draft-only  # Save as drafts only
#   python mcp_servers/email_server.py --dry-run     # Log without sending
#
# Prerequisites:
#   pip install google-auth-oauthlib google-api-python-client
#   OAuth2 credentials configured (see watch-gmail skill)

import os
import sys
import json
import shutil
import logging
import argparse
import base64
from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

sys.path.insert(0, str(Path(__file__).parent.parent))
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("EmailServer")

try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    GMAIL_AVAILABLE = True
except ImportError:
    GMAIL_AVAILABLE = False
    logger.warning("Google API packages not installed.")

# Scopes include send permission
SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.readonly",
]

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"


class EmailServer:
    """Gmail MCP-style server for sending/drafting/searching emails."""

    def __init__(self, vault_path: str, token_path: str = "token.json"):
        self.vault = Path(vault_path)
        self.approved = self.vault / "Approved"
        self.done = self.vault / "Done"
        self.logs = self.vault / "Logs"
        self.pending_approval = self.vault / "Pending_Approval"

        for d in [self.approved, self.done, self.logs, self.pending_approval]:
            d.mkdir(parents=True, exist_ok=True)

        self.token_path = Path(token_path)
        self.service = None

    def authenticate(self) -> bool:
        """Authenticate with Gmail API."""
        if not GMAIL_AVAILABLE:
            logger.error("Google API packages not installed.")
            return False

        if not self.token_path.exists():
            logger.error(
                "No token.json found. Run gmail_watcher.py --auth first "
                "to set up OAuth2 credentials."
            )
            return False

        creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
                self.token_path.write_text(creds.to_json(), encoding="utf-8")
            else:
                logger.error("Credentials expired. Run gmail_watcher.py --auth again.")
                return False

        self.service = build("gmail", "v1", credentials=creds)
        logger.info("[OK] Gmail API authenticated (send scope)")
        return True

    # ──────────────────────────────────
    #  MCP Tools
    # ──────────────────────────────────

    def send_email(self, to: str, subject: str, body: str, html: bool = False) -> dict:
        """Send an email via Gmail."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would send email: To={to}, Subject={subject}")
            return {"status": "dry_run", "to": to, "subject": subject}

        if not self.service:
            if not self.authenticate():
                return {"status": "error", "message": "Authentication failed"}

        try:
            if html:
                message = MIMEMultipart("alternative")
                message.attach(MIMEText(body, "html"))
            else:
                message = MIMEText(body)

            message["to"] = to
            message["subject"] = subject

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            result = self.service.users().messages().send(
                userId="me", body={"raw": raw}
            ).execute()

            logger.info(f"[OK] Email sent to {to}: {subject}")
            self._log_event("email_sent", {
                "to": to,
                "subject": subject,
                "gmail_id": result.get("id"),
            })
            return {"status": "sent", "id": result.get("id")}

        except Exception as e:
            logger.error(f"Send error: {e}")
            return {"status": "error", "message": str(e)}

    def draft_email(self, to: str, subject: str, body: str) -> dict:
        """Create a draft in Gmail."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would draft email: To={to}, Subject={subject}")
            return {"status": "dry_run"}

        if not self.service:
            if not self.authenticate():
                return {"status": "error", "message": "Authentication failed"}

        try:
            message = MIMEText(body)
            message["to"] = to
            message["subject"] = subject

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            result = self.service.users().drafts().create(
                userId="me", body={"message": {"raw": raw}}
            ).execute()

            logger.info(f"[DRAFT] Draft created for {to}: {subject}")
            return {"status": "drafted", "id": result.get("id")}

        except Exception as e:
            logger.error(f"Draft error: {e}")
            return {"status": "error", "message": str(e)}

    def search_emails(self, query: str, max_results: int = 10) -> list:
        """Search Gmail inbox."""
        if not self.service:
            if not self.authenticate():
                return []

        try:
            results = self.service.users().messages().list(
                userId="me", q=query, maxResults=max_results
            ).execute()
            return results.get("messages", [])
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []

    # ──────────────────────────────────
    #  Process Approved Emails
    # ──────────────────────────────────

    def process_approved_emails(self, draft_only: bool = False):
        """Process approved email action files."""
        for f in sorted(self.approved.iterdir()):
            if not f.is_file() or f.suffix != ".md" or f.name == ".gitkeep":
                continue

            content = f.read_text(encoding="utf-8")
            if "type: email_send" not in content and "action: email" not in content:
                continue

            # Parse the action file
            meta = self._parse_frontmatter(content)
            to = meta.get("to", meta.get("target", ""))
            subject = meta.get("subject", "No Subject")
            body = self._extract_body(content)

            if not to:
                logger.warning(f"No recipient in {f.name}, skipping.")
                continue

            logger.info(f"Processing: {f.name} -> {to}")

            if draft_only:
                result = self.draft_email(to, subject, body)
            else:
                result = self.send_email(to, subject, body)

            if result.get("status") in ("sent", "drafted", "dry_run"):
                # Move to Done
                shutil.move(str(f), str(self.done / f.name))
                logger.info(f"  -> Moved to Done/")

    def _parse_frontmatter(self, content: str) -> dict:
        meta = {}
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                for line in parts[1].strip().split("\n"):
                    if ":" in line:
                        key, _, value = line.partition(":")
                        meta[key.strip()] = value.strip()
        return meta

    def _extract_body(self, content: str) -> str:
        """Extract email body from action file."""
        if "## Email Body" in content:
            parts = content.split("## Email Body", 1)
            if len(parts) > 1:
                body = parts[1].strip()
                for marker in ["## ", "---"]:
                    if marker in body:
                        body = body.split(marker, 1)[0].strip()
                return body

        # Fallback
        if "---" in content:
            parts = content.split("---", 2)
            if len(parts) >= 3:
                return parts[2].strip()
        return content

    def _log_event(self, action_type: str, details: dict):
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "email_server",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - Email MCP Server")
    parser.add_argument("--send", action="store_true", help="Send approved emails")
    parser.add_argument("--draft-only", action="store_true", help="Save as drafts only")
    parser.add_argument("--dry-run", action="store_true", help="Log without sending")
    args = parser.parse_args()

    vault_path = os.getenv("VAULT_PATH", str(Path(__file__).parent.parent / "AI_Employee_Vault"))

    print(f"\n{'='*60}")
    print(f"   AI Employee - Email MCP Server")
    print(f"  Vault: {vault_path}")
    print(f"  DRY_RUN: {DRY_RUN}")
    print(f"{'='*60}\n")

    server = EmailServer(vault_path=vault_path)

    if args.dry_run:
        os.environ["DRY_RUN"] = "true"
        server.process_approved_emails()
    elif args.draft_only:
        server.process_approved_emails(draft_only=True)
    elif args.send:
        server.process_approved_emails()
    else:
        parser.print_help()
