# base_watcher.py - Template for all watchers
import time
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime


class BaseWatcher(ABC):
    """Abstract base class for all AI Employee watchers.

    Watchers are lightweight sentinel scripts that monitor external
    sources (file system, email, etc.) and create actionable .md files
    in the Needs_Action folder for Claude Code to process.
    """

    def __init__(self, vault_path: str, check_interval: int = 60):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / "Needs_Action"
        self.inbox = self.vault_path / "Inbox"
        self.done = self.vault_path / "Done"
        self.logs = self.vault_path / "Logs"
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)

        # Ensure required directories exist
        for folder in [self.needs_action, self.inbox, self.done, self.logs]:
            folder.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def check_for_updates(self) -> list:
        """Return list of new items to process."""
        pass

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Create .md file in Needs_Action folder."""
        pass

    def log_action(self, action_type: str, details: str):
        """Append a JSON log entry to today's log file."""
        import json

        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"

        entry = {
            "timestamp": datetime.now().isoformat(),
            "watcher": self.__class__.__name__,
            "action_type": action_type,
            "details": details,
        }

        # Append to log file (one JSON object per line)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

        self.logger.info(f"Logged: {action_type} - {details}")

    def run(self):
        """Main loop: poll for updates and create action files."""
        self.logger.info(f"Starting {self.__class__.__name__} (interval: {self.check_interval}s)")
        while True:
            try:
                items = self.check_for_updates()
                for item in items:
                    action_path = self.create_action_file(item)
                    self.log_action(
                        action_type="action_file_created",
                        details=f"Created {action_path.name}",
                    )
                    self.logger.info(f"Action file created: {action_path}")
            except KeyboardInterrupt:
                self.logger.info("Watcher stopped by user.")
                break
            except Exception as e:
                self.logger.error(f"Error in watcher loop: {e}")
            time.sleep(self.check_interval)
