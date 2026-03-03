# filesystem_watcher.py - Monitors the Inbox folder for new file drops
#
# Usage:
#   python watchers/filesystem_watcher.py
#
# When a file is dropped into AI_Employee_Vault/Inbox/, this watcher:
#   1. Detects the new file via watchdog
#   2. Copies the file to Needs_Action/
#   3. Creates a metadata .md file describing the dropped file
#   4. Logs the event

import os
import sys
import time
import shutil
import logging
from pathlib import Path
from datetime import datetime

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Add parent directory to path so we can import base_watcher
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher


# ──────────────────────────────────────────────
#  Watchdog Event Handler
# ──────────────────────────────────────────────
class InboxHandler(FileSystemEventHandler):
    """Handles file creation events in the Inbox folder."""

    def __init__(self, watcher: "FileSystemWatcher"):
        super().__init__()
        self.watcher = watcher
        self.logger = logging.getLogger("InboxHandler")

    def on_created(self, event):
        if event.is_directory:
            return

        source = Path(event.src_path)

        # Skip hidden files and .gitkeep
        if source.name.startswith("."):
            return

        self.logger.info(f"New file detected: {source.name}")
        self.watcher.process_file(source)


# ──────────────────────────────────────────────
#  File System Watcher
# ──────────────────────────────────────────────
class FileSystemWatcher(BaseWatcher):
    """Watches the Inbox folder for new files using watchdog.

    When a file is dropped into Inbox/:
      1. Copies it to Needs_Action/FILE_<filename>
      2. Creates a metadata .md file in Needs_Action/
      3. Logs the event
    """

    def __init__(self, vault_path: str):
        super().__init__(vault_path, check_interval=5)
        self.observer = Observer()
        self.processed_files: set[str] = set()

    def check_for_updates(self) -> list:
        """Scan Inbox for any files that weren't caught by the event handler."""
        new_files = []
        for item in self.inbox.iterdir():
            if item.is_file() and item.name != ".gitkeep" and item.name not in self.processed_files:
                new_files.append(item)
        return new_files

    def create_action_file(self, item: Path) -> Path:
        """Create metadata .md file in Needs_Action and copy the original."""
        return self.process_file(item)

    def process_file(self, source: Path) -> Path:
        """Process a single file drop: copy + create metadata."""
        if source.name in self.processed_files:
            return self.needs_action / f"FILE_{source.name}.md"

        self.processed_files.add(source.name)

        # Copy the actual file to Needs_Action
        dest_file = self.needs_action / f"FILE_{source.name}"
        try:
            shutil.copy2(source, dest_file)
        except Exception as e:
            self.logger.error(f"Failed to copy {source.name}: {e}")

        # Create metadata markdown file
        now = datetime.now()
        file_size = source.stat().st_size if source.exists() else 0
        file_ext = source.suffix.lower()

        # Determine file type category
        type_map = {
            ".pdf": "document",
            ".doc": "document",
            ".docx": "document",
            ".txt": "text",
            ".md": "markdown",
            ".csv": "data",
            ".xlsx": "spreadsheet",
            ".xls": "spreadsheet",
            ".jpg": "image",
            ".jpeg": "image",
            ".png": "image",
            ".gif": "image",
        }
        file_type = type_map.get(file_ext, "unknown")

        meta_content = f"""---
type: file_drop
original_name: {source.name}
file_type: {file_type}
size_bytes: {file_size}
received: {now.isoformat()}
priority: medium
status: pending
---

## New File Dropped

A new file has been dropped into the Inbox for processing.

| Property | Value |
|----------|-------|
| **Filename** | {source.name} |
| **Type** | {file_type} |
| **Size** | {file_size:,} bytes |
| **Received** | {now.strftime('%Y-%m-%d %H:%M:%S')} |
| **Location** | `Needs_Action/FILE_{source.name}` |

## Suggested Actions
- [ ] Review file contents
- [ ] Categorize and process
- [ ] Move to Done when complete
"""
        meta_path = self.needs_action / f"FILE_{source.name}.md"
        meta_path.write_text(meta_content, encoding="utf-8")

        self.log_action(
            action_type="file_drop_detected",
            details=f"File '{source.name}' ({file_size} bytes, type: {file_type}) copied to Needs_Action",
        )

        self.logger.info(f"[OK] Processed: {source.name} -> Needs_Action/FILE_{source.name}")
        return meta_path

    def run(self):
        """Start the watchdog observer + fallback polling loop."""
        self.logger.info(f"[SCAN] File System Watcher starting...")
        self.logger.info(f"   Watching: {self.inbox}")
        self.logger.info(f"   Output:   {self.needs_action}")

        # Set up watchdog event-driven monitoring
        handler = InboxHandler(self)
        self.observer.schedule(handler, str(self.inbox), recursive=False)
        self.observer.start()

        self.logger.info("[EYE]  Watcher is LIVE - drop files into Inbox/ to process them.")

        try:
            while True:
                # Fallback: also poll for any missed files
                try:
                    items = self.check_for_updates()
                    for item in items:
                        self.process_file(item)
                except Exception as e:
                    self.logger.error(f"Polling error: {e}")
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            self.logger.info("[STOP]  Watcher stopped by user.")
            self.observer.stop()

        self.observer.join()


# ──────────────────────────────────────────────
#  Entry Point
# ──────────────────────────────────────────────
if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Determine vault path
    vault_path = os.getenv(
        "VAULT_PATH",
        str(Path(__file__).parent.parent / "AI_Employee_Vault"),
    )

    print(f"\n{'='*60}")
    print(f"   AI Employee - File System Watcher")
    print(f"  Vault: {vault_path}")
    print(f"{'='*60}\n")

    watcher = FileSystemWatcher(vault_path)
    watcher.run()
