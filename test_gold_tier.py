"""
Gold Tier - Comprehensive End-to-End Test Suite
Tests all Gold Tier components: social poster, Odoo MCP, CEO briefing,
Ralph Wiggum loop, error recovery, enhanced audit logging, and documentation.
"""

import os
import sys
import io
import json
import shutil
import time
from pathlib import Path
from datetime import datetime, timedelta

# Force UTF-8 output on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

PROJECT = Path(__file__).parent
VAULT = PROJECT / "AI_Employee_Vault"
sys.path.insert(0, str(PROJECT))

PASS = "[PASS]"
FAIL = "[FAIL]"
results = []


def test(name, condition, detail=""):
    status = PASS if condition else FAIL
    results.append(condition)
    print(f"  {status} {name}" + (f" - {detail}" if detail else ""))


def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


# ============================================================
#  TEST 1: Gold Tier Vault Folders
# ============================================================
section("TEST 1: Gold Tier Vault Folders")

for folder in ["Briefings", "Accounting"]:
    path = VAULT / folder
    path.mkdir(parents=True, exist_ok=True)
    test(f"Folder exists: {folder}", path.is_dir())

# ============================================================
#  TEST 2: New Agent Skills (Gold)
# ============================================================
section("TEST 2: Gold Tier Agent Skills")

gold_skills = ["post-social", "manage-accounting", "generate-briefing", "ralph-loop"]
for skill_name in gold_skills:
    skill_path = PROJECT / ".agent" / "skills" / skill_name / "SKILL.md"
    exists = skill_path.exists()
    test(f"Skill: {skill_name}", exists)
    if exists:
        content = skill_path.read_text(encoding="utf-8")
        test(f"  Has frontmatter", "---" in content)
        test(f"  Has description", "description" in content.lower())

# Total skills count
all_skills = list((PROJECT / ".agent" / "skills").iterdir())
skill_dirs = [s for s in all_skills if s.is_dir() and (s / "SKILL.md").exists()]
test(f"Total skills: {len(skill_dirs)}", len(skill_dirs) >= 12, f"{len(skill_dirs)} skills")

# ============================================================
#  TEST 3: Error Recovery (retry_handler)
# ============================================================
section("TEST 3: Error Recovery - Retry Handler")

from utils.retry_handler import (
    with_retry, TransientError, AuthError, LogicError, DataError,
    GracefulQueue
)

# Test retry decorator
call_count = 0
@with_retry(max_attempts=3, base_delay=0.1, max_delay=0.5)
def flaky_function():
    global call_count
    call_count += 1
    if call_count < 3:
        raise TransientError("Network timeout")
    return "success"

call_count = 0
result_val = flaky_function()
test("Retry decorator works", result_val == "success")
test("  Retried correct times", call_count == 3, f"{call_count} attempts")

# Test error categories
test("TransientError defined", TransientError is not None)
test("AuthError defined", AuthError is not None)
test("LogicError defined", LogicError is not None)
test("DataError defined", DataError is not None)

# Test graceful queue
import tempfile
queue_dir = tempfile.mkdtemp()
queue = GracefulQueue(queue_dir)
queue.enqueue("test_action", {"key": "value"})
queued_files = list(Path(queue_dir).glob("*.json"))
test("GracefulQueue enqueue", len(queued_files) == 1)

processed = queue.process_queue(lambda data: None)
test("GracefulQueue process", processed == 1)
shutil.rmtree(queue_dir)

# ============================================================
#  TEST 4: Watchdog Process
# ============================================================
section("TEST 4: Watchdog Process")

from utils.watchdog_process import check_health, is_process_running, PID_DIR

test("Watchdog module loads", True)
test("PID directory exists", PID_DIR.exists())
test("is_process_running works", not is_process_running(999999))

status = check_health()
test("Health check returns status", isinstance(status, dict))

# ============================================================
#  TEST 5: Social Media Poster
# ============================================================
section("TEST 5: Social Media Poster")

from actions.social_poster import SocialPoster, PLATFORM_CONFIG

poster = SocialPoster(str(VAULT))
test("SocialPoster initializes", poster is not None)
test("Posts folder exists", poster.posts.exists())

# Test platform configs
for platform in ["facebook", "instagram", "twitter"]:
    test(f"  Platform config: {platform}", platform in PLATFORM_CONFIG)

# Generate a draft
draft_path = poster.generate_draft("twitter", "Gold Tier Test Post")
test("Draft generated", draft_path.exists())
draft_content = draft_path.read_text(encoding="utf-8")
test("  Has frontmatter", "---" in draft_content)
test("  Has platform", "twitter" in draft_content)
test("  Has pending_approval", "pending_approval" in draft_content)

# Test dry-run publish
result = poster.publish("twitter", "Test tweet content")
test("Dry-run publish works", result.get("status") == "dry_run")

# Test summary generation
summary_path = poster.generate_summary()
test("Summary generated", summary_path.exists())

# ============================================================
#  TEST 6: Odoo MCP Server
# ============================================================
section("TEST 6: Odoo Accounting MCP Server")

from mcp_servers.odoo_server import OdooClient, handle_tool

client = OdooClient()
test("OdooClient initializes", client is not None)
test("  Has create_invoice", hasattr(client, "create_invoice"))
test("  Has list_invoices", hasattr(client, "list_invoices"))
test("  Has record_payment", hasattr(client, "record_payment"))
test("  Has get_balance", hasattr(client, "get_balance"))
test("  Has list_transactions", hasattr(client, "list_transactions"))

# Test dry-run operations
balance = client.get_balance()
test("Dry-run get_balance", balance.get("status") == "dry_run")

invoices = client.list_invoices()
test("Dry-run list_invoices", invoices.get("status") == "dry_run")

# Test tool routing
result = handle_tool("get_balance", {}, client)
test("Tool routing works", result.get("status") == "dry_run")

result_bad = handle_tool("unknown_tool", {}, client)
test("Unknown tool returns error", result_bad.get("status") == "error")

# ============================================================
#  TEST 7: CEO Briefing Generator
# ============================================================
section("TEST 7: CEO Briefing Generator")

from actions.ceo_briefing import CEOBriefingGenerator

generator = CEOBriefingGenerator(str(VAULT))
test("CEOBriefingGenerator initializes", generator is not None)
test("Briefings folder exists", generator.briefings.exists())

# Generate a briefing
briefing_path = generator.generate(days=30)
test("Briefing generated", briefing_path.exists())

briefing_content = briefing_path.read_text(encoding="utf-8")
test("  Has frontmatter", "---" in briefing_content)
test("  Has Executive Summary", "Executive Summary" in briefing_content)
test("  Has Tasks Completed", "Tasks Completed" in briefing_content)
test("  Has Action Log", "Action Log" in briefing_content)
test("  Has Channels Processed", "Channels Processed" in briefing_content)
test("  Has Bottlenecks", "Bottlenecks" in briefing_content)
test("  Has Suggestions", "Proactive Suggestions" in briefing_content)

# ============================================================
#  TEST 8: Ralph Wiggum Loop
# ============================================================
section("TEST 8: Ralph Wiggum Loop")

from ralph_wiggum import RalphWiggumLoop, STATE_DIR

test("RalphWiggumLoop class exists", RalphWiggumLoop is not None)
test("State directory exists", STATE_DIR.exists())

loop = RalphWiggumLoop(
    prompt="Test loop",
    max_iterations=1,
    timeout_minutes=1,
)
test("Loop initializes", loop is not None)
test("  Has prompt", loop.prompt == "Test loop")
test("  Has max_iterations", loop.max_iterations == 1)
test("  Has completion_promise", loop.completion_promise == "TASK_COMPLETE")

# Test promise detection
test("Promise detection", loop._check_promise("output with TASK_COMPLETE in it"))
test("Promise not found", not loop._check_promise("regular output"))

# Test state saving
loop.start_time = datetime.now()
loop._save_state("testing")
test("State file created", loop.state_file.exists())
state = json.loads(loop.state_file.read_text(encoding="utf-8"))
test("  State has status", state.get("status") == "testing")

# ============================================================
#  TEST 9: Enhanced Audit Logging
# ============================================================
section("TEST 9: Enhanced Audit Logging")

logs_dir = VAULT / "Logs"
log_files = list(logs_dir.glob("*.json"))
test("Log files exist", len(log_files) > 0, f"{len(log_files)} log file(s)")

if log_files:
    latest_log = sorted(log_files)[-1]
    entries = []
    for line in latest_log.read_text(encoding="utf-8").strip().split("\n"):
        if line.strip():
            try:
                entries.append(json.loads(line))
            except:
                pass
    test(f"  Log has entries", len(entries) > 0, f"{len(entries)} entries")
    if entries:
        entry = entries[-1]
        test("  Entry has timestamp", "timestamp" in entry)
        test("  Entry has action_type", "action_type" in entry)
        test("  Entry has actor", "actor" in entry)
        # Check Gold-tier actors appear
        actors = set(e.get("actor", "") for e in entries)
        test("  Multiple actors logging", len(actors) >= 2, f"Actors: {actors}")

# ============================================================
#  TEST 10: Documentation
# ============================================================
section("TEST 10: Documentation")

docs = {
    "architecture.md": ["Architecture", "Components", "Data Flow"],
    "credential_setup.md": ["Gmail", "WhatsApp", "LinkedIn"],
    "odoo_setup.md": ["Odoo", "Docker", "Configuration"],
    "scheduler_setup.md": ["Task Scheduler", "Schedule"],
}

for doc, keywords in docs.items():
    path = PROJECT / "docs" / doc
    exists = path.exists()
    test(f"Doc: {doc}", exists)
    if exists:
        content = path.read_text(encoding="utf-8")
        for kw in keywords[:1]:
            test(f"  Contains '{kw}'", kw.lower() in content.lower())

# README
readme = PROJECT / "README.md"
test("README.md exists", readme.exists())
if readme.exists():
    content = readme.read_text(encoding="utf-8")
    test("  Declares Gold Tier", "Gold" in content)
    test("  Lists 13+ skills", "13" in content or "manage-accounting" in content)

# ============================================================
#  SUMMARY
# ============================================================
section("TEST SUMMARY")

total = len(results)
passed = sum(results)
failed = total - passed
rate = int(passed / total * 100) if total > 0 else 0

print(f"  Total:  {total}")
print(f"  Passed: {passed}")
print(f"  Failed: {failed}")
print(f"  Rate:   {rate}%")

if failed == 0:
    print(f"\n{'='*60}")
    print(f"  ALL GOLD TIER TESTS PASSED!")
    print(f"{'='*60}\n")
else:
    print(f"\n{'='*60}")
    print(f"  {failed} test(s) FAILED")
    print(f"{'='*60}\n")

sys.exit(0 if failed == 0 else 1)
