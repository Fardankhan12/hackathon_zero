# actions/social_poster.py - Cross-platform social media poster
#
# Supports Facebook, Instagram, and Twitter (X) posting via Playwright.
# All posts go through HITL approval before publishing.
#
# Usage:
#   python actions/social_poster.py --platform facebook --topic "New product launch"
#   python actions/social_poster.py --platform twitter --topic "Industry update"
#   python actions/social_poster.py --platform instagram --topic "Behind the scenes"
#   python actions/social_poster.py --draft-only --topic "Weekly update"

import os
import sys
import json
import logging
import argparse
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
logger = logging.getLogger("SocialPoster")

# Playwright availability
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    logger.warning("Playwright not installed. Run: pip install playwright && playwright install chromium")

PROJECT = Path(__file__).parent.parent
VAULT = Path(os.getenv("VAULT_PATH", str(PROJECT / "AI_Employee_Vault")))
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

PLATFORM_CONFIG = {
    "facebook": {
        "url": "https://www.facebook.com",
        "session_dir": str(PROJECT / ".facebook_session"),
        "max_chars": 63206,
    },
    "instagram": {
        "url": "https://www.instagram.com",
        "session_dir": str(PROJECT / ".instagram_session"),
        "max_chars": 2200,
    },
    "twitter": {
        "url": "https://x.com",
        "session_dir": str(PROJECT / ".twitter_session"),
        "max_chars": 280,
    },
}


class SocialPoster:
    """Cross-platform social media poster with HITL approval."""

    def __init__(self, vault_path=None):
        self.vault = Path(vault_path) if vault_path else VAULT
        self.posts = self.vault / "Posts"
        self.pending = self.vault / "Pending_Approval"
        self.logs = self.vault / "Logs"
        self.posts.mkdir(parents=True, exist_ok=True)
        self.pending.mkdir(parents=True, exist_ok=True)
        self.logs.mkdir(parents=True, exist_ok=True)

    def generate_draft(self, platform, topic, content=None):
        """Generate a social media post draft for approval."""
        now = datetime.now()
        safe_topic = "".join(c if c.isalnum() or c in " -_" else "" for c in topic)[:40]
        filename = f"POST_{platform.upper()}_{safe_topic}_{now.strftime('%Y%m%d')}.md"

        if content is None:
            content = self._generate_content(platform, topic)

        draft = f"""---
type: social_post
platform: {platform}
topic: {topic}
created: {now.isoformat()}
status: pending_approval
max_chars: {PLATFORM_CONFIG.get(platform, {}).get('max_chars', 'N/A')}
char_count: {len(content)}
---

## Post Content

{content}

## Platform Notes
- **Platform:** {platform.title()}
- **Character limit:** {PLATFORM_CONFIG.get(platform, {}).get('max_chars', 'N/A')}
- **Current length:** {len(content)} chars

## To Publish
Move this file to the `Approved/` folder.

## To Reject
Move this file to the `Rejected/` folder.
"""
        filepath = self.posts / filename
        filepath.write_text(draft, encoding="utf-8")

        # Also put in pending approval
        pending_path = self.pending / filename
        pending_path.write_text(draft, encoding="utf-8")

        self._log("social_draft_created", {
            "platform": platform,
            "topic": topic,
            "filename": filename,
            "char_count": len(content),
        })

        logger.info(f"[DRAFT] {platform.title()} draft created: {filename}")
        logger.info(f"   Review in Obsidian -> move to Approved/ to publish")
        return filepath

    def _generate_content(self, platform, topic):
        """Generate platform-appropriate content for a topic."""
        templates = {
            "facebook": f"""Exciting update from our team!

{topic}

We're committed to delivering the best results for our clients. Stay tuned for more updates!

#Business #Growth #Innovation""",

            "instagram": f"""{topic}

Building something amazing, one step at a time.

#Business #Entrepreneurship #Growth #Innovation #BuildInPublic""",

            "twitter": f"""{topic[:200]}

#Business #Growth""",
        }
        return templates.get(platform, f"{topic}\n\n#Business #Update")

    def publish(self, platform, content):
        """Publish content to a social media platform."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would post to {platform}: {content[:80]}...")
            self._log("social_post_dry_run", {
                "platform": platform,
                "content_preview": content[:100],
            })
            return {"status": "dry_run", "platform": platform}

        if not PLAYWRIGHT_AVAILABLE:
            logger.error("Playwright not installed. Cannot publish.")
            return {"status": "error", "message": "Playwright not installed"}

        config = PLATFORM_CONFIG.get(platform)
        if not config:
            logger.error(f"Unknown platform: {platform}")
            return {"status": "error", "message": f"Unknown platform: {platform}"}

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    config["session_dir"], 
                    headless=True,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox"
                    ],
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                browser.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                page = browser.pages[0] if browser.pages else browser.new_page()

                if platform == "facebook":
                    return self._post_facebook(page, content)
                elif platform == "twitter":
                    return self._post_twitter(page, content)
                elif platform == "instagram":
                    return self._post_instagram(page, content)

                browser.close()
        except Exception as e:
            logger.error(f"Failed to post to {platform}: {e}")
            self._log("social_post_failed", {
                "platform": platform,
                "error": str(e),
            })
            return {"status": "error", "message": str(e)}

    def _post_facebook(self, page, content):
        """Post to Facebook."""
        page.goto("https://www.facebook.com")
        page.wait_for_timeout(2000)
        # Click "What's on your mind?"
        composer = page.query_selector('[aria-label="Create a post"]') or \
                   page.query_selector('[aria-label*="What\'s on your mind"]')
        if composer:
            composer.click()
            page.wait_for_timeout(1000)
            # Type content
            text_box = page.query_selector('[aria-label*="What\'s on your mind"]') or \
                       page.query_selector('[contenteditable="true"]')
            if text_box:
                text_box.fill(content)
                page.wait_for_timeout(500)
                # Click Post
                post_btn = page.query_selector('[aria-label="Post"]')
                if post_btn:
                    post_btn.click()
                    page.wait_for_timeout(3000)
                    logger.info("[OK] Posted to Facebook successfully!")
                    self._log("social_post_published", {"platform": "facebook"})
                    return {"status": "success", "platform": "facebook"}
        return {"status": "error", "message": "Could not find Facebook compose area"}

    def _post_twitter(self, page, content):
        """Post to Twitter/X."""
        page.goto("https://x.com/compose/post")
        page.wait_for_timeout(2000)
        text_box = page.query_selector('[data-testid="tweetTextarea_0"]')
        if text_box:
            text_box.fill(content)
            page.wait_for_timeout(500)
            post_btn = page.query_selector('[data-testid="tweetButton"]')
            if post_btn:
                post_btn.click()
                page.wait_for_timeout(3000)
                logger.info("[OK] Posted to Twitter/X successfully!")
                self._log("social_post_published", {"platform": "twitter"})
                return {"status": "success", "platform": "twitter"}
        return {"status": "error", "message": "Could not find Twitter compose area"}

    def _post_instagram(self, page, content):
        """Post to Instagram (creates draft only - IG requires mobile for posting)."""
        logger.info("[INFO] Instagram posting requires mobile app. Draft saved.")
        self._log("social_post_draft_only", {
            "platform": "instagram",
            "reason": "Instagram API requires mobile app for posting",
        })
        return {"status": "draft_only", "platform": "instagram",
                "message": "Instagram requires mobile app for posting. Draft saved."}

    def generate_summary(self, platform=None, days=7):
        """Generate engagement summary for social media activity."""
        now = datetime.now()
        posts = []
        for f in self.posts.glob("POST_*.md"):
            try:
                content = f.read_text(encoding="utf-8")
                if platform and platform.upper() not in f.name:
                    continue
                posts.append({
                    "filename": f.name,
                    "content_preview": content[:200],
                })
            except Exception:
                continue

        summary = f"""---
type: social_summary
generated: {now.isoformat()}
period_days: {days}
platform: {platform or 'all'}
---

# Social Media Summary

## Posts Created: {len(posts)}

| File | Preview |
|------|---------|
"""
        for p in posts[:20]:
            preview = p["content_preview"].replace("\n", " ")[:60]
            summary += f"| {p['filename']} | {preview}... |\n"

        summary += f"\n---\n*Generated by AI Employee on {now.strftime('%Y-%m-%d %H:%M')}*\n"

        summary_file = self.vault / "Briefings" / f"social_summary_{now.strftime('%Y%m%d')}.md"
        summary_file.parent.mkdir(parents=True, exist_ok=True)
        summary_file.write_text(summary, encoding="utf-8")
        logger.info(f"[OK] Social summary saved: {summary_file.name}")
        return summary_file

    def login(self, platform):
        """Interactive login for a social media platform."""
        if not PLAYWRIGHT_AVAILABLE:
            logger.error("Playwright not installed. Cannot login.")
            return

        config = PLATFORM_CONFIG.get(platform)
        if not config:
            logger.error(f"Unknown platform: {platform}")
            return

        logger.info(f"Opening browser for {platform.title()} login...")
        logger.info(f"Please log in manually on the window that opens.")
        logger.info(f"Close the browser window when you are done to save the session.")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    config["session_dir"], 
                    headless=False,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox"
                    ],
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    viewport={"width": 1280, "height": 900}
                )
                browser.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

                page = browser.pages[0] if browser.pages else browser.new_page()
                page.goto(config["url"], timeout=120000)
                
                logger.info(f"Waiting for you to log in to {platform} and close the browser...")
                
                # Wait until all pages are closed by the user
                try:
                    page.wait_for_event("close", timeout=0)
                except Exception:
                    pass
                
                # Extra sleep to ensure cookies write to disk
                import time
                time.sleep(2)
                
                logger.info(f"[OK] Session saved for {platform.title()}")
        except Exception as e:
            logger.error(f"Failed during login for {platform}: {e}")

    def _log(self, action_type, details):
        """Log social media events."""
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "social_poster",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


# ---- Entry Point ----
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - Social Media Poster")
    parser.add_argument("--platform", choices=["facebook", "instagram", "twitter"],
                        default="facebook", help="Target platform")
    parser.add_argument("--topic", help="Post topic")
    parser.add_argument("--content", help="Custom post content")
    parser.add_argument("--draft-only", action="store_true", help="Only create draft")
    parser.add_argument("--summary", action="store_true", help="Generate engagement summary")
    parser.add_argument("--login", action="store_true", help="Interactive login for the platform")
    args = parser.parse_args()

    poster = SocialPoster()

    if args.login:
        poster.login(args.platform)
    elif args.summary:
        poster.generate_summary(args.platform)
    else:
        if not args.topic:
            parser.error("--topic is required unless using --summary or --login")
        poster.generate_draft(args.platform, args.topic, args.content)
        if not args.draft_only:
            logger.info("Draft created. Move to Approved/ to publish.")
