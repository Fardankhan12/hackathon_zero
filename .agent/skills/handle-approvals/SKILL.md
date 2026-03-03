---
name: handle-approvals
description: Process human-in-the-loop approvals by watching Approved/ and Rejected/ folders
---

# Handle Approvals Skill

Process the human-in-the-loop (HITL) approval workflow for sensitive actions.

## When to Use
- When files appear in `Approved/` folder (human approved an action)
- When files appear in `Rejected/` folder (human rejected an action)
- When checking for pending approvals that are expiring
- As part of the orchestrator's regular processing cycle

## How HITL Works

```
AI creates action → Pending_Approval/ → Human reviews in Obsidian
                                          ├── Moves to Approved/  → AI executes
                                          └── Moves to Rejected/  → AI logs & skips
```

## Steps

1. **Scan** `AI_Employee_Vault/Approved/` for files
2. **For each approved file**, parse the frontmatter:
   - `action` — what to do (payment, email_send, linkedin_post, etc.)
   - `amount` — for financial actions
   - `target` — recipient/destination
3. **Execute** the approved action:
   - `email_send` → Use the `send-email` skill
   - `linkedin_post` → Use the `post-linkedin` skill
   - `payment` → Log for manual payment processing (never auto-pay)
   - `other` → Execute per plan instructions
4. **Move** executed file to `Done/`
5. **Log** the execution to `AI_Employee_Vault/Logs/`

6. **Scan** `AI_Employee_Vault/Rejected/` for files
7. **For each rejected file**:
   - Log the rejection reason
   - Move to `Done/` with `status: rejected`
   - No action taken

8. **Check expiry** in `Pending_Approval/`:
   - If `expires` timestamp has passed, alert the user
   - Move expired items to `Done/` with `status: expired`

9. **Update Dashboard** with approval counts

## Approval Request Format

When creating an approval request, use this format:

```markdown
---
type: approval_request
action: email_send
target: newclient@example.com
subject: Proposal for Project X
created: 2026-02-27T10:00:00
expires: 2026-02-28T10:00:00
status: pending
---

## Action Details
Send email to newclient@example.com with proposal attached.

## Risk Assessment
- New contact (not in known contacts list)
- Contains pricing information

## To Approve
Move this file to the `/Approved` folder.

## To Reject
Move this file to the `/Rejected` folder.
```

## Running

```bash
# Check and process approvals
python orchestrator.py --once

# The orchestrator automatically handles approvals each cycle
```

## Rules (from Company Handbook)

| Action | Auto-Approve | Always Needs Approval |
|--------|--------------|-----------------------|
| Email reply to known contact | ✅ | |
| Email to new contact | | ✅ |
| Payment < $50 recurring | ✅ | |
| Payment > $100 or new payee | | ✅ |
| Scheduled LinkedIn post | | ✅ |
| File create/read | ✅ | |
| File delete | | ✅ |

## Security
- Never bypass the approval workflow for financial actions
- Log all approvals and rejections with timestamps
- Expired approvals must be re-submitted — never auto-approve expired items
