---
name: post-linkedin
description: Generate and publish LinkedIn posts about business to drive sales and engagement
---

# Post LinkedIn Skill

Auto-generate and publish LinkedIn posts about your business to drive engagement and sales.

## When to Use
- When creating scheduled LinkedIn content
- When promoting business services or achievements
- When the orchestrator triggers a scheduled posting task
- When a post draft in `Plans/` is approved

## Prerequisites
- Playwright installed: `pip install playwright && playwright install chromium`
- LinkedIn session saved (see `watch-linkedin` skill for setup)
- Post drafts in `AI_Employee_Vault/Plans/` or `AI_Employee_Vault/Posts/`

## Steps

1. **Check** for approved post drafts:
   - Look in `AI_Employee_Vault/Approved/` for files with `type: linkedin_post`
   - Or look in `AI_Employee_Vault/Posts/` for scheduled posts
2. **Read** the post content and any attached media paths
3. **Validate** content against `Company_Handbook.md` rules:
   - No confidential business data
   - Professional tone
   - Appropriate hashtags
4. **If DRY_RUN mode**: Log the post content and exit
5. **Launch** Playwright with persistent LinkedIn session
6. **Navigate** to LinkedIn post creation
7. **Enter** post text and attach media if provided
8. **Post** the content
9. **Log** the action with post URL to `AI_Employee_Vault/Logs/`
10. **Move** the draft file to `AI_Employee_Vault/Done/`
11. **Update Dashboard**

## Post Draft Format

Create drafts in `AI_Employee_Vault/Posts/`:

```markdown
---
type: linkedin_post
scheduled: 2026-02-28T09:00:00
status: pending_approval
topic: business_update
---

## Post Content

🚀 Excited to share our latest project milestone!

We just completed [achievement] for [client/project].

Key results:
• Result 1
• Result 2
• Result 3

#BusinessGrowth #Innovation #AIAutomation
```

## Running

```bash
# Post all approved drafts
python actions/linkedin_poster.py --post

# Dry run (preview without posting)
python actions/linkedin_poster.py --dry-run

# Generate a post about a topic
python actions/linkedin_poster.py --generate "Q1 business results"
```

## HITL Workflow
1. AI generates post draft → saves to `Posts/` with `status: pending_approval`
2. Human reviews in Obsidian → moves to `Approved/` if good
3. Poster picks up approved posts and publishes
4. Post moves to `Done/` with the LinkedIn URL logged

## Rules
- **All posts require human approval** before publishing
- Maximum 1 post per day to avoid spam
- Include relevant hashtags (3-5 max)
- Follow `Company_Handbook.md` brand guidelines
- Never post client-confidential information
