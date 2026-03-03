---
name: post-social
description: Generate and publish social media posts (Facebook, Instagram, Twitter) with HITL approval
---

# Post Social Skill

Generate cross-platform social media posts with HITL approval workflow.

## When to Use
- When a social media post needs to be drafted
- When approved posts need publishing
- When engagement summaries are needed

## Supported Platforms
- **Facebook** — Full post with text, max 63K chars
- **Instagram** — Caption with hashtags, max 2200 chars (draft only, requires mobile to publish)
- **Twitter/X** — Short post, max 280 chars

## Workflow
1. Generate draft: `python actions/social_poster.py --platform facebook --topic "Your topic"`
2. Draft saved to `Posts/` and `Pending_Approval/`
3. Review in Obsidian
4. Move to `Approved/` to publish, or `Rejected/` to skip
5. Orchestrator picks up approved posts and publishes

## Commands
```bash
# Draft for specific platform
python actions/social_poster.py --platform twitter --topic "Weekly update"

# Draft only (no auto-publish)
python actions/social_poster.py --draft-only --topic "Product launch"

# Generate engagement summary
python actions/social_poster.py --summary --platform facebook
```

## Prerequisites
- Playwright: `pip install playwright && playwright install chromium`
- Login sessions for each platform (run watcher with --login)
