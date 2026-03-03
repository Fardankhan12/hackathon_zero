# actions/linkedin_poster.py - LinkedIn auto-poster for the AI Employee
#
# Usage:
#   python actions/linkedin_poster.py --post         # Post approved drafts
#   python actions/linkedin_poster.py --dry-run      # Preview without posting
#   python actions/linkedin_poster.py --generate "topic"  # Generate a post draft
#
# Prerequisites:
#   pip install playwright && playwright install chromium
#   LinkedIn session saved via linkedin_watcher.py --login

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
logger = logging.getLogger("LinkedInPoster")

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    logger.warning("Playwright not installed. Run: pip install playwright && playwright install chromium")

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"


class LinkedInPoster:
    """Posts content to LinkedIn using Playwright browser automation."""

    def __init__(self, vault_path: str, session_path: str = ".linkedin_session"):
        self.vault = Path(vault_path)
        self.posts = self.vault / "Posts"
        self.approved = self.vault / "Approved"
        self.done = self.vault / "Done"
        self.logs = self.vault / "Logs"
        self.plans = self.vault / "Plans"

        for d in [self.posts, self.approved, self.done, self.logs]:
            d.mkdir(parents=True, exist_ok=True)

        self.session_path = Path(session_path)

    def get_approved_posts(self) -> list[Path]:
        """Find approved LinkedIn post drafts."""
        posts = []

        # Check Approved/ folder
        for f in self.approved.iterdir():
            if f.is_file() and f.suffix == ".md" and f.name != ".gitkeep":
                content = f.read_text(encoding="utf-8")
                if "type: linkedin_post" in content:
                    posts.append(f)

        # Check Posts/ folder for scheduled posts
        for f in self.posts.iterdir():
            if f.is_file() and f.suffix == ".md" and f.name != ".gitkeep":
                content = f.read_text(encoding="utf-8")
                if "status: approved" in content:
                    posts.append(f)

        return posts

    def extract_post_content(self, filepath: Path) -> str:
        """Extract the post text from a draft file."""
        content = filepath.read_text(encoding="utf-8")

        # Find the Post Content section
        if "## Post Content" in content:
            parts = content.split("## Post Content", 1)
            if len(parts) > 1:
                post_text = parts[1].strip()
                # Remove any subsequent sections
                for marker in ["## ", "---", "```"]:
                    if marker in post_text:
                        post_text = post_text.split(marker, 1)[0].strip()
                return post_text

        # Fallback: return everything after frontmatter
        if "---" in content:
            parts = content.split("---", 2)
            if len(parts) >= 3:
                return parts[2].strip()

        return content

    def post_to_linkedin(self, text: str) -> bool:
        """Post content to LinkedIn using Playwright."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would post to LinkedIn:\n{text[:200]}...")
            return True

        if not PLAYWRIGHT_AVAILABLE:
            logger.error("Playwright not installed.")
            return False

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    str(self.session_path),
                    headless=True,
                    viewport={"width": 1280, "height": 900},
                )
                page = browser.pages[0] if browser.pages else browser.new_page()

                # Go to LinkedIn feed
                page.goto("https://www.linkedin.com/feed/", timeout=30000)
                page.wait_for_load_state("networkidle", timeout=15000)

                # Click "Start a post" button
                start_post = page.query_selector('[class*="share-box-feed-entry__trigger"]')
                if not start_post:
                    start_post = page.query_selector('button:has-text("Start a post")')

                if start_post:
                    start_post.click()
                    time.sleep(2)

                    # Type the post content
                    editor = page.query_selector('[role="textbox"]')
                    if editor:
                        editor.fill(text)
                        time.sleep(1)

                        # Click Post button
                        post_btn = page.query_selector('button:has-text("Post")')
                        if post_btn:
                            post_btn.click()
                            time.sleep(3)
                            logger.info("[OK] Posted to LinkedIn successfully!")
                            browser.close()
                            return True

                logger.error("Could not find post elements on LinkedIn")
                browser.close()
                return False

        except Exception as e:
            logger.error(f"LinkedIn posting error: {e}")
            return False

    def post_approved(self):
        """Post all approved drafts."""
        posts = self.get_approved_posts()

        if not posts:
            logger.info("No approved posts to publish.")
            return

        for post_file in posts:
            text = self.extract_post_content(post_file)
            if not text:
                logger.warning(f"Empty post content in {post_file.name}")
                continue

            logger.info(f"Posting: {post_file.name}")
            success = self.post_to_linkedin(text)

            if success:
                # Move to Done
                import shutil
                done_dest = self.done / post_file.name
                shutil.move(str(post_file), str(done_dest))
                logger.info(f"  -> Moved to Done/")

                # Log
                self._log_event("linkedin_posted", {
                    "file": post_file.name,
                    "content_preview": text[:100],
                    "dry_run": DRY_RUN,
                })

    def generate_draft(self, topic: str):
        """Generate a LinkedIn post draft for human review."""
        now = datetime.now()

        draft = f"""---
type: linkedin_post
topic: {topic}
created: {now.isoformat()}
scheduled: {now.isoformat()}
status: pending_approval
---

## Post Content

🚀 [Write your post about: {topic}]

Share your insights, achievements, or updates here.

Key points:
• Point 1
• Point 2
• Point 3

What are your thoughts? Let me know in the comments! 👇

#BusinessGrowth #Innovation

---
*Draft generated by AI Employee. Review and move to Approved/ to publish.*
"""
        filename = f"POST_{topic.replace(' ', '_')[:30]}_{now.strftime('%Y%m%d')}.md"
        filepath = self.posts / filename
        filepath.write_text(draft, encoding="utf-8")
        logger.info(f"[DRAFT] Draft created: {filename}")
        logger.info(f"   Review in Obsidian -> move to Approved/ to publish")

    def _log_event(self, action_type: str, details: dict):
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "linkedin_poster",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - LinkedIn Poster")
    parser.add_argument("--post", action="store_true", help="Post approved drafts")
    parser.add_argument("--dry-run", action="store_true", help="Preview without posting")
    parser.add_argument("--generate", type=str, help="Generate a draft about a topic")
    args = parser.parse_args()

    vault_path = os.getenv("VAULT_PATH", str(Path(__file__).parent.parent / "AI_Employee_Vault"))

    print(f"\n{'='*60}")
    print(f"   AI Employee - LinkedIn Poster")
    print(f"  Vault: {vault_path}")
    print(f"  DRY_RUN: {DRY_RUN}")
    print(f"{'='*60}\n")

    poster = LinkedInPoster(vault_path=vault_path)

    if args.generate:
        poster.generate_draft(args.generate)
    elif args.dry_run:
        os.environ["DRY_RUN"] = "true"
        poster.post_approved()
    elif args.post:
        poster.post_approved()
    else:
        parser.print_help()
