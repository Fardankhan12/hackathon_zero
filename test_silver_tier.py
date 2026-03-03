"""
Silver Tier - Comprehensive End-to-End Test Suite
Tests all Silver Tier components without requiring external API keys.
"""

import os
import sys
import io
import json
import shutil
import time

# Force UTF-8 output on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
from pathlib import Path
from datetime import datetime, timedelta

# Setup
PROJECT = Path(__file__).parent
VAULT = PROJECT / "AI_Employee_Vault"
sys.path.insert(0, str(PROJECT))

PASS = "[PASS]"
FAIL = "[FAIL]"
results = []


def test(name, condition, detail=""):
    status = PASS if condition else FAIL
    results.append((name, status, detail))
    print(f"  {status} {name}" + (f" - {detail}" if detail else ""))
    return condition


def divider(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


# ──────────────────────────────────────────────
#  TEST 1: Vault Structure
# ──────────────────────────────────────────────
divider("TEST 1: Vault Folder Structure")

required_folders = [
    "Inbox", "Needs_Action", "Done", "Plans", "Posts",
    "Logs", "Pending_Approval", "Approved", "Rejected",
]
for folder in required_folders:
    test(f"Folder exists: {folder}", (VAULT / folder).is_dir())

required_files = ["Dashboard.md", "Company_Handbook.md", "Business_Goals.md"]
for f in required_files:
    test(f"File exists: {f}", (VAULT / f).is_file())


# ──────────────────────────────────────────────
#  TEST 2: Agent Skills
# ──────────────────────────────────────────────
divider("TEST 2: Agent Skills")

required_skills = [
    "process-inbox", "update-dashboard", "watch-gmail",
    "watch-whatsapp", "watch-linkedin", "post-linkedin",
    "create-plan", "handle-approvals", "send-email",
]
skills_dir = PROJECT / ".agent" / "skills"
for skill in required_skills:
    skill_file = skills_dir / skill / "SKILL.md"
    exists = skill_file.is_file()
    test(f"Skill: {skill}", exists)
    if exists:
        content = skill_file.read_text(encoding="utf-8")
        test(f"  Has frontmatter", content.startswith("---"))
        test(f"  Has description", "description:" in content)


# ──────────────────────────────────────────────
#  TEST 3: Watcher Scripts
# ──────────────────────────────────────────────
divider("TEST 3: Watcher Scripts")

watchers = [
    "base_watcher.py",
    "filesystem_watcher.py",
    "gmail_watcher.py",
    "whatsapp_watcher.py",
    "linkedin_watcher.py",
]
for w in watchers:
    watcher_path = PROJECT / "watchers" / w
    test(f"Watcher: {w}", watcher_path.is_file(),
         f"{watcher_path.stat().st_size} bytes" if watcher_path.is_file() else "MISSING")


# ──────────────────────────────────────────────
#  TEST 4: File Watcher -> Needs_Action Flow
# ──────────────────────────────────────────────
divider("TEST 4: File Watcher -> Needs_Action Pipeline")

# Create test file
test_file = VAULT / "Inbox" / "silver_test_invoice.txt"
test_file.write_text("Invoice #9999 from Silver Tier Test Client - $500", encoding="utf-8")
test("Test file created in Inbox/", test_file.exists())

# Run the watcher's check_for_updates + process each file
from watchers.filesystem_watcher import FileSystemWatcher
watcher = FileSystemWatcher(str(VAULT))
new_files = watcher.check_for_updates()
for f in new_files:
    watcher.process_file(f)

# Check results
action_md = VAULT / "Needs_Action" / "FILE_silver_test_invoice.txt.md"
action_raw = VAULT / "Needs_Action" / "FILE_silver_test_invoice.txt"
test("Action .md created in Needs_Action/", action_md.is_file())
test("Raw file copied to Needs_Action/", action_raw.is_file())

if action_md.is_file():
    content = action_md.read_text(encoding="utf-8")
    test("  Has YAML frontmatter", "---" in content)
    test("  Has type: file_drop", "type: file_drop" in content)
    test("  Has original filename", "silver_test_invoice.txt" in content)


# ──────────────────────────────────────────────
#  TEST 5: Orchestrator Plan Creation
# ──────────────────────────────────────────────
divider("TEST 5: Orchestrator - Plan Creation (--plan)")

from orchestrator import Orchestrator
orch = Orchestrator(str(VAULT))

# Count plans before
plans_before = len(list(VAULT.glob("Plans/PLAN_*.md")))

# Run orchestrator with plan creation
orch.run_once(create_plans=True)

# Count plans after
plans_after = len(list(VAULT.glob("Plans/PLAN_*.md")))
new_plans = plans_after - plans_before
test("New Plan.md created in Plans/", new_plans > 0, f"{new_plans} new plan(s)")

# Check plan content
latest_plan = sorted(VAULT.glob("Plans/PLAN_*silver*.md"))
if latest_plan:
    plan_content = latest_plan[-1].read_text(encoding="utf-8")
    test("  Plan has frontmatter", "---" in plan_content)
    test("  Plan has type: action_plan", "type: action_plan" in plan_content)
    test("  Plan has steps checklist", "[ ]" in plan_content)
    test("  Plan references source file", "FILE_silver_test" in plan_content)
else:
    test("  Plan content check", False, "No silver plan found")

# Check item moved to Done
test("Action item moved to Done/", not action_md.is_file(),
     "Still in Needs_Action" if action_md.is_file() else "Moved")


# ──────────────────────────────────────────────
#  TEST 6: HITL Approval Workflow
# ──────────────────────────────────────────────
divider("TEST 6: HITL Approval Workflow")

# Create a pending approval
approval_file = VAULT / "Pending_Approval" / "TEST_APPROVAL_payment.md"
approval_file.write_text("""---
type: approval_request
action: payment
amount: 250.00
target: Test Client
created: {now}
expires: {expires}
status: pending
---

## Payment Details
- Amount: $250.00
- To: Test Client
- Reference: Silver Tier Test

## To Approve
Move to /Approved folder.

## To Reject
Move to /Rejected folder.
""".format(
    now=datetime.now().isoformat(),
    expires=(datetime.now() + timedelta(hours=24)).isoformat()
), encoding="utf-8")
test("Approval request created in Pending_Approval/", approval_file.is_file())

# Simulate user approving - move to Approved
approved_dest = VAULT / "Approved" / "TEST_APPROVAL_payment.md"
shutil.move(str(approval_file), str(approved_dest))
test("File moved to Approved/ (simulating user)", approved_dest.is_file())

# Run orchestrator to process approvals
orch2 = Orchestrator(str(VAULT))
orch2.run_once()

# Check it was processed
test("Approved item moved to Done/", not approved_dest.is_file())
done_approval = list(VAULT.glob("Done/TEST_APPROVAL_payment*"))
test("Approved item in Done/", len(done_approval) > 0)

# Test rejection flow
reject_file = VAULT / "Pending_Approval" / "TEST_REJECT_email.md"
reject_file.write_text("""---
type: approval_request
action: email_send
target: spam@test.com
status: pending
---

## Rejected Test
This should be rejected.
""", encoding="utf-8")
rejected_dest = VAULT / "Rejected" / "TEST_REJECT_email.md"
shutil.move(str(reject_file), str(rejected_dest))
test("File moved to Rejected/ (simulating user)", rejected_dest.is_file())

orch3 = Orchestrator(str(VAULT))
orch3.run_once()
test("Rejected item moved to Done/", not rejected_dest.is_file())
done_reject = list(VAULT.glob("Done/TEST_REJECT_email*"))
test("Rejected item in Done/", len(done_reject) > 0)


# ──────────────────────────────────────────────
#  TEST 7: LinkedIn Poster (Dry Run)
# ──────────────────────────────────────────────
divider("TEST 7: LinkedIn Poster - Dry Run")

os.environ["DRY_RUN"] = "true"

from actions.linkedin_poster import LinkedInPoster
poster = LinkedInPoster(str(VAULT))

# Generate a draft
poster.generate_draft("Silver Tier Test Post")
draft_files = list(VAULT.glob("Posts/POST_Silver_Tier_Test*.md"))
test("LinkedIn draft generated in Posts/", len(draft_files) > 0)

if draft_files:
    draft = draft_files[0]
    content = draft.read_text(encoding="utf-8")
    test("  Draft has frontmatter", "type: linkedin_post" in content)
    test("  Draft has pending_approval status", "pending_approval" in content)
    test("  Draft has Post Content section", "## Post Content" in content)


# ──────────────────────────────────────────────
#  TEST 8: Email Server (Dry Run)
# ──────────────────────────────────────────────
divider("TEST 8: Email MCP Server - Dry Run")

from mcp_servers.email_server import EmailServer
email = EmailServer(str(VAULT))

# Test dry-run send
result = email.send_email("test@example.com", "Test Subject", "Test body")
test("Email dry-run send", result.get("status") == "dry_run")
test("  Returns recipient", result.get("to") == "test@example.com")

# Test dry-run draft
result2 = email.draft_email("test@example.com", "Draft Subject", "Draft body")
test("Email dry-run draft", result2.get("status") == "dry_run")


# ──────────────────────────────────────────────
#  TEST 9: Gmail Watcher (Structure Check)
# ──────────────────────────────────────────────
divider("TEST 9: Gmail Watcher - Structure Check")

from watchers.gmail_watcher import GmailWatcher
gw = GmailWatcher(str(VAULT))
test("GmailWatcher initializes", gw is not None)
test("  Tracks processed IDs", hasattr(gw, "processed_ids"))
test("  Has check_for_updates()", hasattr(gw, "check_for_updates"))
test("  Has create_action_file()", hasattr(gw, "create_action_file"))


# ──────────────────────────────────────────────
#  TEST 10: WhatsApp Watcher (Structure Check)
# ──────────────────────────────────────────────
divider("TEST 10: WhatsApp Watcher - Structure Check")

from watchers.whatsapp_watcher import WhatsAppWatcher
wa = WhatsAppWatcher(str(VAULT))
test("WhatsAppWatcher initializes", wa is not None)
test("  Has keyword list", len(wa.keywords) > 0)
test("  Keywords include 'urgent'", "urgent" in wa.keywords)
test("  Keywords include 'invoice'", "invoice" in wa.keywords)
test("  Has check_for_updates()", hasattr(wa, "check_for_updates"))
test("  Has create_action_file()", hasattr(wa, "create_action_file"))


# ──────────────────────────────────────────────
#  TEST 11: LinkedIn Watcher (Structure Check)
# ──────────────────────────────────────────────
divider("TEST 11: LinkedIn Watcher - Structure Check")

from watchers.linkedin_watcher import LinkedInWatcher
lw = LinkedInWatcher(str(VAULT))
test("LinkedInWatcher initializes", lw is not None)
test("  Has keyword list", len(lw.keywords) > 0)
test("  Has check_for_updates()", hasattr(lw, "check_for_updates"))
test("  Has login()", hasattr(lw, "login"))


# ──────────────────────────────────────────────
#  TEST 12: Dashboard Updated
# ──────────────────────────────────────────────
divider("TEST 12: Dashboard Status")

dashboard = VAULT / "Dashboard.md"
test("Dashboard.md exists", dashboard.is_file())
if dashboard.is_file():
    content = dashboard.read_text(encoding="utf-8")
    test("  Has System Status section", "System Status" in content)
    test("  Has Pending Tasks section", "Pending" in content)
    test("  Has timestamp", "Updated:" in content or "updated" in content.lower())


# ──────────────────────────────────────────────
#  TEST 13: Audit Logging
# ──────────────────────────────────────────────
divider("TEST 13: Audit Logging")

log_files = list(VAULT.glob("Logs/*.json"))
test("Log files exist", len(log_files) > 0, f"{len(log_files)} log file(s)")

if log_files:
    latest_log = sorted(log_files)[-1]
    lines = latest_log.read_text(encoding="utf-8").strip().split("\n")
    test("  Log has entries", len(lines) > 0, f"{len(lines)} entries")
    if lines:
        entry = json.loads(lines[-1])
        test("  Entry has timestamp", "timestamp" in entry)
        test("  Entry has action_type", "action_type" in entry)
        test("  Entry has actor", "actor" in entry)


# ──────────────────────────────────────────────
#  TEST 14: Scheduler Guide
# ──────────────────────────────────────────────
divider("TEST 14: Documentation")

test("scheduler_setup.md exists", (PROJECT / "docs" / "scheduler_setup.md").is_file())
test("README.md exists", (PROJECT / "README.md").is_file())
test("requirements.txt exists", (PROJECT / "requirements.txt").is_file())

reqs = (PROJECT / "requirements.txt").read_text(encoding="utf-8")
test("  Has watchdog", "watchdog" in reqs)
test("  Has playwright", "playwright" in reqs)
test("  Has google-auth", "google-auth" in reqs)
test("  Has google-api", "google-api" in reqs)

readme = (PROJECT / "README.md").read_text(encoding="utf-8")
test("README declares Silver Tier", "Silver Tier" in readme)


# ──────────────────────────────────────────────
#  SUMMARY
# ──────────────────────────────────────────────
divider("TEST SUMMARY")

passed = sum(1 for _, s, _ in results if s == PASS)
failed = sum(1 for _, s, _ in results if s == FAIL)
total = len(results)

print(f"  Total:  {total}")
print(f"  Passed: {passed}")
print(f"  Failed: {failed}")
print(f"  Rate:   {passed/total*100:.0f}%")

if failed:
    print(f"\n  FAILURES:")
    for name, status, detail in results:
        if status == FAIL:
            print(f"    {FAIL} {name}" + (f" - {detail}" if detail else ""))

print(f"\n{'='*60}")
print(f"  {'🎉 ALL TESTS PASSED!' if failed == 0 else f'⚠️  {failed} TEST(S) FAILED'}")
print(f"{'='*60}\n")

sys.exit(0 if failed == 0 else 1)
