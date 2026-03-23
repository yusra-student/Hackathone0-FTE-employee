---
name: ai-employee
description: |
  AI Employee (Digital FTE) - Autonomous agent for managing personal and business affairs.
  Monitors Gmail, WhatsApp, filesystems; creates plans; executes actions via MCP servers;
  and maintains Obsidian vault as knowledge base. Human-in-the-loop for sensitive actions.
---

# AI Employee (Digital FTE) Skill

Autonomous agent for managing personal and business affairs 24/7.

## Architecture

```
Perception (Watchers) → Reasoning (Qwen Code) → Action (MCP Servers)
                              ↓
                      Memory (Obsidian)
```

## Quick Start

### Start the System

```bash
# Navigate to vault
cd "C:\Users\yusra waheed\OneDrive\Documents\GitHub\Hackathone0-FTE-employee\AI_Employee_Vault"

# Start orchestrator (runs all watchers)
python orchestrator.py . --auto

# Or start individual watchers
python watchers\gmail_watcher.py .
python watchers\whatsapp_watcher.py .
python watchers\filesystem_watcher.py .
```

### Process Pending Items

```bash
# Generate plans for pending items
python plan_generator.py .

# Process approved actions
python approval_processor.py .

# Run scheduled tasks
python scheduler.py . --task daily-briefing
python scheduler.py . --task weekly-audit
```

## Folder Structure

```
AI_Employee_Vault/
├── Dashboard.md              # Real-time summary
├── Company_Handbook.md       # Rules of engagement
├── Business_Goals.md         # Q1/Q2 objectives
├── Inbox/                    # Raw incoming items
├── Needs_Action/             # Items requiring processing
├── In_Progress/<agent>/      # Claimed tasks
├── Pending_Approval/         # Awaiting human approval
├── Approved/                 # Approved actions (triggers execution)
├── Rejected/                 # Rejected actions
├── Done/                     # Completed tasks
├── Plans/                    # Generated plan files
├── Briefings/                # CEO briefings
├── Accounting/               # Transaction logs
└── Logs/                     # Audit logs
```

## Core Capabilities

### 1. Email Processing (Gmail Watcher)

Monitors Gmail for new unread/important messages.

```bash
# Start Gmail watcher
python watchers/gmail_watcher.py . --interval 120
```

**Setup Required:**
1. Enable Gmail API
2. Download `credentials.json` to `watchers/credentials/`
3. First run opens browser for OAuth

**Action File Format:**
```markdown
---
type: email
from: sender@example.com
subject: Invoice Request
received: 2026-01-07T10:30:00
priority: high
status: pending
---

# Email Received
**From:** sender@example.com
**Subject:** Invoice Request

## Email Content
...
```

### 2. WhatsApp Processing (Playwright-based)

Monitors WhatsApp Web for urgent keywords.

```bash
# Start WhatsApp watcher
python watchers/whatsapp_watcher.py . --interval 60
```

**Setup Required:**
1. `pip install playwright`
2. `playwright install`
3. First run requires QR code scan

**Keywords Monitored:**
- urgent, asap, emergency, invoice, payment, help, important, deadline

### 3. File System Monitoring

Watches Inbox folder for dropped files.

```bash
# Start file watcher
python watchers/filesystem_watcher.py . --interval 30
```

**Usage:**
- Drop files into `Inbox/` folder
- Watcher creates metadata file in `Needs_Action/`

### 4. Plan Generation

Creates structured plans for tasks.

```bash
# Generate plans for all pending items
python plan_generator.py .

# Or process single task
python plan_generator.py . --process-all
```

**Plan Format:**
```markdown
---
type: email
priority: high
created: 2026-01-07T10:30:00
status: pending
---

# Email Processing Plan

## Objective
Process email from client regarding invoice

## Steps
- [ ] Read and understand email content
- [ ] Check sender in contacts
- [ ] Draft reply following Company Handbook rules
- [ ] Review draft for accuracy

## Approval Requirements
✓ This task can be executed autonomously.

## Completion Criteria
- [ ] All checkboxes complete
- [ ] Action logged in audit log
- [ ] Source file moved to /Done
```

### 5. Human-in-the-Loop Approval

For sensitive actions (payments, social posts, emails to new contacts).

**Workflow:**
1. AI creates approval request in `/Pending_Approval/`
2. Human reviews and moves to `/Approved/` or `/Rejected/`
3. Approval processor executes approved actions
4. Result logged, file moved to `/Done/`

```bash
# Start approval processor
python approval_processor.py . --interval 30
```

**Approval Request Format:**
```markdown
---
type: linkedin_post_request
created: 2026-01-07T10:30:00
status: pending
visibility: PUBLIC
---

# LinkedIn Post Approval Request

## Post Content
Excited to share our latest project! #AI #Automation

## To Approve
Move this file to /Approved to publish.

## To Reject
Move this file to /Rejected to discard.
```

### 6. LinkedIn Auto-Posting

Posts updates to LinkedIn (with approval).

```bash
# Create draft post (requires approval)
python watchers/linkedin_poster.py create-draft -m "Your message here"

# Post directly (no approval)
python watchers/linkedin_poster.py post -m "Your message here"

# Process approved posts
python watchers/linkedin_poster.py process-approved

# Generate post ideas
python watchers/linkedin_poster.py generate-ideas
```

**Setup Required:**
1. Create LinkedIn App at developers.linkedin.com
2. Get Client ID and Secret
3. Set environment variables:
   ```
   LINKEDIN_CLIENT_ID=your_id
   LINKEDIN_CLIENT_SECRET=your_secret
   LINKEDIN_ACCESS_TOKEN=your_token
   LINKEDIN_PERSON_URN=urn:li:person:ABC123
   ```

### 7. Scheduling (Daily/Weekly Tasks)

Automated briefings and audits.

```bash
# Daily briefing (8 AM)
python scheduler.py . --task daily-briefing

# Weekly audit (Sunday)
python scheduler.py . --task weekly-audit

# Process pending items
python scheduler.py . --task process-pending
```

**Windows Task Scheduler Setup:**
```batch
# Run once as Administrator
setup_windows_scheduler.bat
```

**Linux/Mac Cron Setup:**
```bash
# Edit crontab
crontab -e

# Add entries:
# Daily briefing at 8 AM
0 8 * * * python /path/to/scheduler.py /path/to/vault --task daily-briefing

# Weekly audit on Sunday 7 AM
0 7 * * 0 python /path/to/scheduler.py /path/to/vault --task weekly-audit
```

## Human-in-the-Loop Patterns

### Payment Approval

**Trigger:** Payment > $500 (configurable in Company_Handbook.md)

**AI Creates:**
```markdown
---
type: payment_request
amount: 750.00
recipient: Vendor ABC
reason: Invoice #1234
created: 2026-01-07T10:30:00
---

# Payment Approval Request

**Amount:** $750.00
**To:** Vendor ABC
**Reason:** Invoice #1234

Move to /Approved to process.
```

### Social Media Approval

**All social posts require approval** (Silver tier safety).

### Email to New Contacts

**Trigger:** Reply to sender not in known contacts.

## Company Handbook Rules

Edit `Company_Handbook.md` to customize:

```markdown
## Financial Rules
- Flag any payment over $500 for human approval
- Never initiate payments to new recipients without approval
- Recurring payments under $50 can be auto-approved

## Communication Rules
- Response time target: Within 24 hours
- Flag urgent keywords: "urgent", "asap", "emergency"
- Never send messages to new contacts without approval
```

## Business Goals Alignment

AI references `Business_Goals.md` for:
- Revenue targets
- Active projects
- Subscription audit rules
- Key metrics to track

## Audit Logging

All actions logged to `Logs/`:

```json
{
  "timestamp": "2026-01-07T10:30:00Z",
  "action_type": "linkedin_post",
  "actor": "ai_employee",
  "target": "LinkedIn",
  "parameters": {"post_text": "..."},
  "approval_status": "approved",
  "approved_by": "human",
  "result": "success"
}
```

## Error Recovery

### Watcher Crashes

Orchestrator automatically restarts crashed watchers.

### MCP Server Errors

- Retry with exponential backoff
- Log error and continue with next task
- Flag for human review if critical

### Approval Timeouts

- Approvals older than 48 hours flagged
- Weekly audit reports stalled approvals

## Monitoring & Health

### Check System Status

```bash
# View orchestrator status
python orchestrator.py . status

# Check MCP server health
python .qwen/skills/browsing-with-playwright/scripts/verify.py

# View recent logs
type Logs\orchestrator_*.log
```

### Dashboard Updates

Dashboard.md auto-updated with:
- Items in Inbox
- Items Needing Action
- Pending Approvals
- Completed Today

## Security Rules

1. **Credentials never sync** - .env, tokens stay local
2. **Cloud owns drafts only** - Requires Local approval
3. **Single-writer rule** - Only Local writes Dashboard.md
4. **Claim-by-move** - Prevents double-processing

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Gmail watcher fails | Re-run OAuth, check credentials.json |
| WhatsApp session expired | Re-scan QR code |
| MCP server not responding | Run verify.py, restart server |
| Approval not processing | Check approval_processor.py running |
| Plans not generated | Run plan_generator.py manually |

## Silver Tier Checklist

- [x] Obsidian vault with Dashboard.md
- [x] Company_Handbook.md with rules
- [x] Business_Goals.md with objectives
- [x] Gmail Watcher script
- [x] WhatsApp Watcher script (Playwright)
- [x] File System Watcher script
- [x] Orchestrator master process
- [x] MCP server (Playwright) setup
- [x] Human-in-the-Loop approval workflow
- [x] Plan.md generation logic
- [x] Scheduling (cron/Task Scheduler)
- [x] LinkedIn auto-posting capability
- [x] All functionality as Agent Skills

## Next Steps (Gold Tier)

1. Integrate Odoo ERP for accounting
2. Facebook/Instagram integration
3. Twitter (X) integration
4. Weekly CEO Briefing generation
5. Ralph Wiggum loop for autonomous completion
6. Comprehensive audit logging

---
*AI Employee Skill v0.1 (Silver Tier)*
