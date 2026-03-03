# utils/watchdog_process.py - Monitor and auto-restart critical processes
#
# Usage:
#   python utils/watchdog_process.py              # Monitor all processes
#   python utils/watchdog_process.py --once       # Single health check

import os
import sys
import time
import json
import signal
import logging
import argparse
import subprocess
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
logger = logging.getLogger("Watchdog")

PROJECT = Path(__file__).parent.parent
VAULT = Path(os.getenv("VAULT_PATH", str(PROJECT / "AI_Employee_Vault")))
PID_DIR = PROJECT / ".pids"
PID_DIR.mkdir(exist_ok=True)


# Critical processes to monitor
PROCESSES = {
    "orchestrator": {
        "cmd": [sys.executable, str(PROJECT / "orchestrator.py")],
        "critical": True,
    },
    "filesystem_watcher": {
        "cmd": [sys.executable, str(PROJECT / "watchers" / "filesystem_watcher.py")],
        "critical": True,
    },
    "gmail_watcher": {
        "cmd": [sys.executable, str(PROJECT / "watchers" / "gmail_watcher.py")],
        "critical": False,
    },
}


def is_process_running(pid):
    """Check if a process with the given PID is running."""
    if pid is None:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def get_stored_pid(name):
    """Read PID from file."""
    pid_file = PID_DIR / f"{name}.pid"
    if pid_file.exists():
        try:
            return int(pid_file.read_text().strip())
        except (ValueError, IOError):
            return None
    return None


def store_pid(name, pid):
    """Write PID to file."""
    pid_file = PID_DIR / f"{name}.pid"
    pid_file.write_text(str(pid))


def clear_pid(name):
    """Remove PID file."""
    pid_file = PID_DIR / f"{name}.pid"
    if pid_file.exists():
        pid_file.unlink()


def log_event(action, details):
    """Log watchdog events to the audit log."""
    logs_dir = VAULT / "Logs"
    logs_dir.mkdir(exist_ok=True)
    log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"
    entry = {
        "timestamp": datetime.now().isoformat(),
        "actor": "watchdog",
        "action_type": action,
        "details": details,
    }
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def start_process(name, config):
    """Start a process and record its PID."""
    logger.info(f"[START] Starting {name}...")
    try:
        proc = subprocess.Popen(
            config["cmd"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        store_pid(name, proc.pid)
        log_event("process_started", f"{name} started with PID {proc.pid}")
        logger.info(f"[OK] {name} started (PID: {proc.pid})")
        return proc.pid
    except Exception as e:
        logger.error(f"[FAIL] Failed to start {name}: {e}")
        log_event("process_start_failed", f"{name}: {e}")
        return None


def check_health():
    """Check all processes and restart any that have stopped."""
    status = {}
    for name, config in PROCESSES.items():
        pid = get_stored_pid(name)
        running = is_process_running(pid)
        status[name] = {
            "pid": pid,
            "running": running,
            "critical": config["critical"],
        }

        if not running and pid is not None:
            logger.warning(f"[DOWN] {name} (PID {pid}) is not running!")
            clear_pid(name)
            if config["critical"]:
                new_pid = start_process(name, config)
                status[name]["restarted"] = True
                status[name]["new_pid"] = new_pid
                log_event("process_restarted", f"{name} restarted (old PID {pid} -> new PID {new_pid})")
            else:
                logger.info(f"[SKIP] {name} is non-critical, not auto-restarting")
                log_event("process_down", f"{name} is down (non-critical, not restarting)")

    return status


def health_summary(status):
    """Print health summary."""
    logger.info("=" * 50)
    logger.info("  Process Health Check")
    logger.info("=" * 50)
    for name, info in status.items():
        state = "[OK]" if info["running"] else "[DOWN]"
        pid_info = f"PID {info['pid']}" if info["pid"] else "not tracked"
        restarted = " (RESTARTED)" if info.get("restarted") else ""
        logger.info(f"  {state} {name}: {pid_info}{restarted}")
    logger.info("=" * 50)


def run_continuous(interval=60):
    """Continuously monitor processes."""
    logger.info(f"[LOOP] Watchdog monitoring every {interval}s - Ctrl+C to stop")
    try:
        while True:
            status = check_health()
            health_summary(status)
            time.sleep(interval)
    except KeyboardInterrupt:
        logger.info("[STOP] Watchdog stopped by user.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - Watchdog Process Monitor")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    parser.add_argument("--interval", type=int, default=60, help="Check interval in seconds")
    args = parser.parse_args()

    if args.once:
        status = check_health()
        health_summary(status)
    else:
        run_continuous(args.interval)
