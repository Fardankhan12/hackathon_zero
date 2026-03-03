# orchestrator.py - Master process for the AI Employee
#
# Usage:
#   python orchestrator.py           # Continuous monitoring mode
#   python orchestrator.py --once    # Process once and exit
#
# This script:
#   1. Scans Needs_Action/ for pending .md action files
#   2. Logs each processed item to Logs/
#   3. Moves processed files to Done/
#   4. Updates Dashboard.md with current vault state

import os
import sys
import json
import shutil
import logging
import argparse
import time
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("Orchestrator")


class Orchestrator:
    """Master orchestrator that processes the AI Employee vault."""

    def __init__(self, vault_path: str):
        self.vault = Path(vault_path)
        self.needs_action = self.vault / "Needs_Action"
        self.done = self.vault / "Done"
        self.logs = self.vault / "Logs"
        self.plans = self.vault / "Plans"
        self.inbox = self.vault / "Inbox"
        self.pending_approval = self.vault / "Pending_Approval"
        self.approved = self.vault / "Approved"
        self.rejected = self.vault / "Rejected"
        self.posts = self.vault / "Posts"
        self.dashboard = self.vault / "Dashboard.md"

        # Ensure directories exist
        for folder in [
            self.needs_action, self.done, self.logs, self.plans,
            self.inbox, self.pending_approval, self.approved,
            self.rejected, self.posts,
        ]:
            folder.mkdir(parents=True, exist_ok=True)

    # ──────────────────────────────────
    #  Core Processing
    # ──────────────────────────────────
    def get_pending_items(self) -> list[Path]:
        """Get all .md files in Needs_Action/ that are action items."""
        items = []
        for f in sorted(self.needs_action.iterdir()):
            if f.is_file() and f.suffix == ".md" and f.name != ".gitkeep":
                items.append(f)
        return items

    def process_item(self, item: Path) -> dict:
        """Process a single action item from Needs_Action/.

        Returns a log entry dict.
        """
        logger.info(f"Processing: {item.name}")

        # Read the action file
        content = item.read_text(encoding="utf-8")

        # Parse frontmatter for metadata
        metadata = self._parse_frontmatter(content)

        # Create a log entry
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": "item_processed",
            "actor": "orchestrator",
            "file": item.name,
            "metadata": metadata,
            "result": "success",
        }

        # Move the .md file to Done/
        done_dest = self.done / item.name
        if done_dest.exists():
            # Avoid name collision - add timestamp
            stem = item.stem
            done_dest = self.done / f"{stem}_{datetime.now().strftime('%H%M%S')}{item.suffix}"
        shutil.move(str(item), str(done_dest))
        logger.info(f"  [OK] Moved to Done: {done_dest.name}")

        # Also move the associated raw file if it exists
        # e.g. FILE_test.txt.md has a companion FILE_test.txt
        if item.name.startswith("FILE_") and item.name.endswith(".md"):
            raw_name = item.name[:-3]  # strip .md
            raw_file = self.needs_action / raw_name
            if raw_file.exists():
                raw_dest = self.done / raw_name
                shutil.move(str(raw_file), str(raw_dest))
                logger.info(f"  [OK] Moved raw file to Done: {raw_name}")

        return log_entry

    def log_entries(self, entries: list[dict]):
        """Write log entries to today's log file."""
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        with open(log_file, "a", encoding="utf-8") as f:
            for entry in entries:
                f.write(json.dumps(entry) + "\n")

    # ──────────────────────────────────
    #  Dashboard Update
    # ──────────────────────────────────
    def update_dashboard(self):
        """Regenerate Dashboard.md with current vault state."""
        now = datetime.now()

        # Count items in each folder
        inbox_count = self._count_files(self.inbox)
        needs_action_count = self._count_files(self.needs_action)
        pending_count = self._count_files(self.pending_approval)
        done_today = self._count_files_today(self.done)

        # Get recent log entries
        recent_logs = self._get_recent_logs(limit=10)

        # Build pending tasks table
        pending_items = self.get_pending_items()
        if pending_items:
            pending_rows = ""
            for i, item in enumerate(pending_items, 1):
                meta = self._parse_frontmatter(item.read_text(encoding="utf-8"))
                ftype = meta.get("type", "unknown")
                priority = meta.get("priority", "medium")
                received = meta.get("received", "-")
                if len(received) > 19:
                    received = received[:19]
                pending_rows += f"| {i} | {item.name} | {ftype} | {received} | {priority} |\n"
        else:
            pending_rows = "| - | No pending tasks | - | - | - |\n"

        # Build recent activity table
        if recent_logs:
            activity_rows = ""
            for log in recent_logs:
                ts = log.get("timestamp", "-")
                if len(ts) > 19:
                    ts = ts[:19]
                action = log.get("action_type", "-")
                details = log.get("details", log.get("file", "-"))
                status = "[OK] Done" if log.get("result") == "success" else "[WAIT] Pending"
                activity_rows += f"| {ts} | {action} | {details} | {status} |\n"
        else:
            activity_rows = "| - | System initialized | Bronze tier setup complete | [OK] Done |\n"

        # Determine watcher status
        watcher_status = "🟢 Online" if needs_action_count > 0 or done_today > 0 else "🟡 Standby"

        dashboard_content = f"""---
title: AI Employee Dashboard
last_updated: {now.isoformat()}
version: 0.1.0
---

#  AI Employee Dashboard

## System Status
| Component | Status | Last Check |
|-----------|--------|------------|
| File Watcher | {watcher_status} | {now.strftime('%Y-%m-%d %H:%M')} |
| Orchestrator | 🟢 Online | {now.strftime('%Y-%m-%d %H:%M')} |

## Pending Tasks
> Items in `/Needs_Action/` awaiting processing.

| # | File | Type | Received | Priority |
|---|------|------|----------|----------|
{pending_rows}
## Recent Activity
> Last 10 completed actions.

| Timestamp | Action | Details | Status |
|-----------|--------|---------|--------|
{activity_rows}
## Quick Stats
- **Inbox items:** {inbox_count}
- **Needs Action:** {needs_action_count}
- **Pending Approval:** {pending_count}
- **Completed today:** {done_today}

---
*Auto-updated by AI Employee v0.1 at {now.strftime('%Y-%m-%d %H:%M:%S')}*
"""
        self.dashboard.write_text(dashboard_content, encoding="utf-8")
        logger.info(f"[DASH] Dashboard updated - {needs_action_count} pending, {done_today} done today")

    # ──────────────────────────────────
    #  Helpers
    # ──────────────────────────────────
    def _count_files(self, folder: Path) -> int:
        if not folder.exists():
            return 0
        return sum(1 for f in folder.iterdir() if f.is_file() and f.name != ".gitkeep")

    def _count_files_today(self, folder: Path) -> int:
        if not folder.exists():
            return 0
        today = datetime.now().strftime("%Y-%m-%d")
        count = 0
        for f in folder.iterdir():
            if f.is_file() and f.name != ".gitkeep":
                mtime = datetime.fromtimestamp(f.stat().st_mtime)
                if mtime.strftime("%Y-%m-%d") == today:
                    count += 1
        return count

    def _parse_frontmatter(self, content: str) -> dict:
        """Extract YAML-like frontmatter from markdown content."""
        meta = {}
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                for line in parts[1].strip().split("\n"):
                    if ":" in line:
                        key, _, value = line.partition(":")
                        meta[key.strip()] = value.strip()
        return meta

    def _get_recent_logs(self, limit: int = 10) -> list[dict]:
        """Read the most recent log entries across all log files."""
        entries = []
        log_files = sorted(self.logs.glob("*.json"), reverse=True)
        for log_file in log_files[:3]:  # Check last 3 days
            try:
                for line in log_file.read_text(encoding="utf-8").strip().split("\n"):
                    if line.strip():
                        entries.append(json.loads(line))
            except Exception:
                continue
            if len(entries) >= limit:
                break
        return entries[:limit]

    # ──────────────────────────────────
    #  Plan Creation (Reasoning Loop)
    # ──────────────────────────────────
    def create_plan(self, item: Path) -> Path:
        """Create a Plan.md for an action item based on its type."""
        content = item.read_text(encoding="utf-8")
        metadata = self._parse_frontmatter(content)
        now = datetime.now()

        item_type = metadata.get("type", "unknown")
        priority = metadata.get("priority", "medium")
        sender = metadata.get("from", "Unknown")
        subject = metadata.get("subject", item.name)

        # Determine steps based on item type
        if item_type == "email":
            steps = [
                "[ ] Read full email content",
                "[ ] Determine if reply is needed",
                "[ ] Draft reply (route to Pending_Approval if new contact)",
                "[ ] Send reply via Email MCP server",
                "[ ] Archive original email",
            ]
            category = "Communication"
        elif item_type == "file_drop":
            steps = [
                "[ ] Identify file type and contents",
                "[ ] Categorize the file (invoice, document, report, etc.)",
                "[ ] Process according to category rules",
                "[ ] File in appropriate location",
                "[ ] Update records if needed",
            ]
            category = "File Processing"
        elif "linkedin" in item_type:
            steps = [
                "[ ] Review LinkedIn notification",
                "[ ] Assess business relevance",
                "[ ] Draft response if needed (route to Pending_Approval)",
                "[ ] Update CRM/contacts if new lead",
            ]
            category = "Social Media"
        else:
            steps = [
                "[ ] Review the action item",
                "[ ] Determine required response",
                "[ ] Execute or escalate to human",
                "[ ] Log outcome",
            ]
            category = "General"

        # Build the plan
        steps_md = "\n".join(f"- {s}" for s in steps)
        needs_approval = item_type == "email" and "new" in sender.lower()

        plan_content = f"""---
created: {now.isoformat()}
source: {item.name}
type: action_plan
category: {category}
status: pending
priority: {priority}
requires_approval: {str(needs_approval).lower()}
---

# Plan: {subject}

## Source
- **File:** {item.name}
- **Type:** {item_type}
- **From:** {sender}
- **Priority:** {priority}

## Steps
{steps_md}

## Approval Required
{"Yes - route to Pending_Approval/ before executing." if needs_approval else "No - standard processing."}

---
*Plan generated by Orchestrator at {now.strftime('%Y-%m-%d %H:%M:%S')}*
"""
        plan_name = f"PLAN_{item.stem}_{now.strftime('%Y%m%d_%H%M%S')}.md"
        plan_path = self.plans / plan_name
        plan_path.write_text(plan_content, encoding="utf-8")

        logger.info(f"  [PLAN] Plan created: {plan_name}")

        # Log the plan creation
        self.log_entries([{
            "timestamp": now.isoformat(),
            "action_type": "plan_created",
            "actor": "orchestrator",
            "file": plan_name,
            "source": item.name,
            "result": "success",
        }])

        return plan_path

    # ──────────────────────────────────
    #  HITL Approval Processing
    # ──────────────────────────────────
    def check_approvals(self):
        """Process approved and rejected items."""
        approved_count = 0
        rejected_count = 0

        # Process approved items
        for f in sorted(self.approved.iterdir()):
            if not f.is_file() or f.suffix != ".md" or f.name == ".gitkeep":
                continue

            content = f.read_text(encoding="utf-8")
            metadata = self._parse_frontmatter(content)
            action = metadata.get("action", metadata.get("type", "unknown"))

            logger.info(f"  [OK] Approved: {f.name} (action: {action})")

            # Move to Done after processing
            done_dest = self.done / f.name
            if done_dest.exists():
                done_dest = self.done / f"{f.stem}_{datetime.now().strftime('%H%M%S')}{f.suffix}"
            shutil.move(str(f), str(done_dest))

            self.log_entries([{
                "timestamp": datetime.now().isoformat(),
                "action_type": "approval_executed",
                "actor": "orchestrator",
                "file": f.name,
                "action": action,
                "approval_status": "approved",
                "result": "success",
            }])
            approved_count += 1

        # Process rejected items
        for f in sorted(self.rejected.iterdir()):
            if not f.is_file() or f.suffix != ".md" or f.name == ".gitkeep":
                continue

            logger.info(f"  [X] Rejected: {f.name}")

            done_dest = self.done / f.name
            if done_dest.exists():
                done_dest = self.done / f"{f.stem}_{datetime.now().strftime('%H%M%S')}{f.suffix}"
            shutil.move(str(f), str(done_dest))

            self.log_entries([{
                "timestamp": datetime.now().isoformat(),
                "action_type": "approval_rejected",
                "actor": "orchestrator",
                "file": f.name,
                "approval_status": "rejected",
                "result": "skipped",
            }])
            rejected_count += 1

        if approved_count or rejected_count:
            logger.info(f"  Approvals: {approved_count} approved, {rejected_count} rejected")

        # Check for expired approvals in Pending_Approval
        for f in sorted(self.pending_approval.iterdir()):
            if not f.is_file() or f.suffix != ".md" or f.name == ".gitkeep":
                continue
            content = f.read_text(encoding="utf-8")
            metadata = self._parse_frontmatter(content)
            expires = metadata.get("expires", "")
            if expires:
                try:
                    exp_dt = datetime.fromisoformat(expires)
                    if datetime.now() > exp_dt:
                        logger.warning(f"  [EXPIRED] Expired: {f.name}")
                except ValueError:
                    pass

    # ──────────────────────────────────
    #  Main Run
    # ──────────────────────────────────
    def run_once(self, create_plans: bool = False):
        """Process all pending items once, then update dashboard."""
        # Check HITL approvals first
        self.check_approvals()

        items = self.get_pending_items()
        if not items:
            logger.info("No pending items in Needs_Action/")
        else:
            log_entries = []
            for item in items:
                # Create a plan if requested
                if create_plans:
                    self.create_plan(item)

                entry = self.process_item(item)
                log_entries.append(entry)
            self.log_entries(log_entries)
            logger.info(f"Processed {len(log_entries)} items")

        self.update_dashboard()

    def run_continuous(self, interval: int = 30, create_plans: bool = False):
        """Continuously monitor and process items."""
        logger.info(f"[LOOP] Orchestrator running (check every {interval}s) - press Ctrl+C to stop")
        try:
            while True:
                self.run_once(create_plans=create_plans)
                time.sleep(interval)
        except KeyboardInterrupt:
            logger.info("[STOP]  Orchestrator stopped by user.")


# ──────────────────────────────────
#  Entry Point
# ──────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee Orchestrator")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process pending items once and exit",
    )
    parser.add_argument(
        "--plan",
        action="store_true",
        help="Create Plan.md for each action item before processing",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Seconds between checks in continuous mode (default: 30)",
    )
    args = parser.parse_args()

    vault_path = os.getenv(
        "VAULT_PATH",
        str(Path(__file__).parent / "AI_Employee_Vault"),
    )

    print(f"\n{'='*60}")
    print(f"   AI Employee - Orchestrator")
    print(f"  Vault: {vault_path}")
    print(f"  Mode:  {'Single run' if args.once else 'Continuous'}")
    print(f"  Plans: {'[PLAN] On' if args.plan else '[FAST] Off'}")
    print(f"{'='*60}\n")

    orchestrator = Orchestrator(vault_path)

    if args.once:
        orchestrator.run_once(create_plans=args.plan)
    else:
        orchestrator.run_continuous(interval=args.interval, create_plans=args.plan)

