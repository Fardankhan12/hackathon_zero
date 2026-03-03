# ralph_wiggum.py - Autonomous multi-step task completion loop
#
# The "Ralph Wiggum" pattern: keeps Claude working on a task until
# completion, using either promise-based or file-movement detection.
#
# Usage:
#   python ralph_wiggum.py --prompt "Process all files in Needs_Action" --max-iterations 10
#   python ralph_wiggum.py --prompt "Generate CEO briefing" --completion-promise "TASK_COMPLETE"
#   python ralph_wiggum.py --status                        # Check running loops

import os
import sys
import json
import time
import logging
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent if Path(__file__).parent.name != "hackathon_zero" else Path(__file__).parent))
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("RalphWiggum")

PROJECT = Path(__file__).parent
VAULT = Path(os.getenv("VAULT_PATH", str(PROJECT / "AI_Employee_Vault")))
STATE_DIR = PROJECT / ".ralph_state"
STATE_DIR.mkdir(exist_ok=True)


class RalphWiggumLoop:
    """Autonomous task completion loop.

    Two completion strategies:
    1. Promise-based: Claude outputs a completion marker
    2. File-movement: Task file moves to Done/
    """

    def __init__(self, prompt, max_iterations=10, completion_promise="TASK_COMPLETE",
                 watch_file=None, timeout_minutes=30):
        self.prompt = prompt
        self.max_iterations = max_iterations
        self.completion_promise = completion_promise
        self.watch_file = Path(watch_file) if watch_file else None
        self.timeout_minutes = timeout_minutes
        self.state_file = STATE_DIR / f"loop_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        self.iteration = 0
        self.start_time = None
        self.output_history = []

    def _save_state(self, status="running"):
        """Persist loop state to disk."""
        state = {
            "prompt": self.prompt,
            "status": status,
            "iteration": self.iteration,
            "max_iterations": self.max_iterations,
            "started": self.start_time.isoformat() if self.start_time else None,
            "last_updated": datetime.now().isoformat(),
            "completion_promise": self.completion_promise,
            "watch_file": str(self.watch_file) if self.watch_file else None,
            "output_lines": len(self.output_history),
        }
        self.state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")

    def _check_promise(self, output):
        """Check if the output contains the completion promise."""
        return self.completion_promise in output

    def _check_file_moved(self):
        """Check if the watched file has been moved to Done/."""
        if not self.watch_file:
            return False
        # If the original file no longer exists, it was moved
        if not self.watch_file.exists():
            done_path = VAULT / "Done" / self.watch_file.name
            return done_path.exists()
        return False

    def _check_timeout(self):
        """Check if the loop has exceeded the timeout."""
        if not self.start_time:
            return False
        elapsed = (datetime.now() - self.start_time).total_seconds() / 60
        return elapsed > self.timeout_minutes

    def _execute_step(self):
        """Execute one iteration of the task."""
        self.iteration += 1
        logger.info(f"[ITER {self.iteration}/{self.max_iterations}] Executing task...")

        # Build the prompt with context from previous iterations
        context_prompt = self.prompt
        if self.output_history:
            context_prompt += f"\n\n--- Previous output (iteration {self.iteration - 1}) ---\n"
            context_prompt += self.output_history[-1][:2000]  # Last 2K chars
            context_prompt += "\n--- Continue working on this task ---"

        # Execute via orchestrator
        try:
            result = subprocess.run(
                [sys.executable, str(PROJECT / "orchestrator.py"), "--once", "--plan"],
                capture_output=True, text=True, timeout=300,
                cwd=str(PROJECT),
            )
            output = result.stdout + result.stderr
            self.output_history.append(output)
            return output
        except subprocess.TimeoutExpired:
            logger.warning(f"[TIMEOUT] Iteration {self.iteration} timed out after 5 minutes")
            return "TIMEOUT"
        except Exception as e:
            logger.error(f"[ERROR] Iteration {self.iteration}: {e}")
            return f"ERROR: {e}"

    def run(self):
        """Run the completion loop."""
        self.start_time = datetime.now()
        logger.info(f"[START] Ralph Wiggum Loop started")
        logger.info(f"  Prompt: {self.prompt[:100]}...")
        logger.info(f"  Max iterations: {self.max_iterations}")
        logger.info(f"  Completion: {self.completion_promise}")
        logger.info(f"  Timeout: {self.timeout_minutes} minutes")

        self._save_state("running")
        self._log("ralph_loop_started", {
            "prompt": self.prompt[:200],
            "max_iterations": self.max_iterations,
        })

        while self.iteration < self.max_iterations:
            # Check timeout
            if self._check_timeout():
                logger.warning("[TIMEOUT] Loop exceeded time limit")
                self._save_state("timeout")
                self._log("ralph_loop_timeout", {"iterations": self.iteration})
                return "timeout"

            # Execute step
            output = self._execute_step()
            self._save_state("running")

            # Check completion: promise-based
            if self._check_promise(output):
                logger.info(f"[COMPLETE] Task completed via promise at iteration {self.iteration}")
                self._save_state("completed")
                self._log("ralph_loop_completed", {
                    "method": "promise",
                    "iterations": self.iteration,
                })
                return "completed"

            # Check completion: file-movement
            if self._check_file_moved():
                logger.info(f"[COMPLETE] Task completed via file movement at iteration {self.iteration}")
                self._save_state("completed")
                self._log("ralph_loop_completed", {
                    "method": "file_movement",
                    "iterations": self.iteration,
                })
                return "completed"

            # Check if nothing left to do
            needs_action = VAULT / "Needs_Action"
            pending_items = [f for f in needs_action.iterdir()
                            if f.is_file() and f.name != ".gitkeep"] if needs_action.exists() else []
            if not pending_items:
                logger.info(f"[COMPLETE] No more pending items at iteration {self.iteration}")
                self._save_state("completed")
                self._log("ralph_loop_completed", {
                    "method": "inbox_empty",
                    "iterations": self.iteration,
                })
                return "completed"

            # Brief pause between iterations
            time.sleep(2)

        # Max iterations reached
        logger.warning(f"[MAX] Reached max iterations ({self.max_iterations})")
        self._save_state("max_iterations")
        self._log("ralph_loop_max_iterations", {"iterations": self.iteration})
        return "max_iterations"

    def _log(self, action_type, details):
        """Log Ralph Wiggum events."""
        logs_dir = VAULT / "Logs"
        logs_dir.mkdir(exist_ok=True)
        log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "ralph_wiggum",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


def list_loops():
    """List all Ralph Wiggum loop states."""
    states = []
    for f in sorted(STATE_DIR.glob("loop_*.json")):
        try:
            state = json.loads(f.read_text(encoding="utf-8"))
            states.append(state)
        except Exception:
            continue

    if not states:
        print("No Ralph Wiggum loops found.")
        return

    print(f"\n{'='*60}")
    print("  Ralph Wiggum Loop History")
    print(f"{'='*60}")
    for s in states[-10:]:  # Last 10
        status = s.get("status", "unknown")
        iters = s.get("iteration", 0)
        started = s.get("started", "?")
        prompt = s.get("prompt", "")[:60]
        print(f"  [{status.upper():10}] Iter {iters}/{s.get('max_iterations',0)} | {started} | {prompt}...")
    print(f"{'='*60}\n")


# ---- Entry Point ----
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - Ralph Wiggum Loop")
    parser.add_argument("--prompt", help="Task prompt to execute")
    parser.add_argument("--max-iterations", type=int, default=10, help="Max loop iterations")
    parser.add_argument("--completion-promise", default="TASK_COMPLETE", help="Completion marker")
    parser.add_argument("--watch-file", help="File to watch for Done/ movement")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout in minutes")
    parser.add_argument("--status", action="store_true", help="Show loop status")
    args = parser.parse_args()

    if args.status:
        list_loops()
    elif args.prompt:
        loop = RalphWiggumLoop(
            prompt=args.prompt,
            max_iterations=args.max_iterations,
            completion_promise=args.completion_promise,
            watch_file=args.watch_file,
            timeout_minutes=args.timeout,
        )
        result = loop.run()
        print(f"\nLoop result: {result}")
    else:
        parser.print_help()
