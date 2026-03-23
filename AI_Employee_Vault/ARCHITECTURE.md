# AI Employee Architecture - Gold Tier

**Version:** 0.1 (Gold Tier)  
**Last Updated:** March 23, 2026  
**Status:** Production-Ready

---

## System Overview

The AI Employee is a **local-first, agent-driven, human-in-the-loop** automation system that manages personal and business affairs 24/7. It uses Qwen Code as the reasoning engine, Obsidian as the knowledge base, Python watchers for perception, and MCP servers for action.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXTERNAL SOURCES                             │
├─────────────┬─────────────┬──────────────┬─────────────────────┤
│    Gmail    │  WhatsApp   │  Bank APIs   │  Social Media       │
│             │             │  (Odoo)      │  (LinkedIn, Twitter,│
│             │             │              │   Facebook, IG)     │
└──────┬──────┴──────┬──────┴───────┬──────┴──────────┬──────────┘
       │             │              │                 │
       ▼             ▼              ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                    PERCEPTION LAYER (Watchers)                  │
│  ┌────────────┐ ┌──────────────┐ ┌────────────┐ ┌─────────────┐ │
│  │Gmail       │ │WhatsApp      │ │File System │ │Social Media │ │
│  │Watcher     │ │Watcher       │ │Watcher     │ │Watchers     │ │
│  │(OAuth2)    │ │(Playwright)  │ │(Polling)   │ │(APIs)       │ │
│  └─────┬──────┘ └──────┬───────┘ └─────┬──────┘ └──────┬──────┘ │
└────────┼────────────────┼───────────────┼────────────────┼───────┘
         │                │               │                │
         ▼                ▼               ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    OBSIDIAN VAULT (Memory/GUI)                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Folders (Claim-by-Move Pattern):                         │  │
│  │ /Inbox → /Needs_Action → /In_Progress → /Done            │  │
│  │ /Pending_Approval → /Approved → /Rejected                │  │
│  │ /Plans/, /Briefings/, /Accounting/, /Logs/               │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │ Core Files:                                              │  │
│  │ Dashboard.md, Company_Handbook.md, Business_Goals.md     │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REASONING LAYER (Qwen Code)                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  Ralph Wiggum Loop (Autonomous Multi-Step Completion)     │ │
│  │  1. Read task from Plans/                                 │ │
│  │  2. Process Needs_Action items                            │ │
│  │  3. Create plans, execute, request approvals              │ │
│  │  4. Check completion promise → Exit or Loop               │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬────────────────────────────────┘
                                 │
              ┌──────────────────┴───────────────────┐
              ▼                                      ▼
┌────────────────────────────┐    ┌────────────────────────────────┐
│    HUMAN-IN-THE-LOOP       │    │         ACTION LAYER           │
│  ┌──────────────────────┐  │    │  ┌─────────────────────────┐   │
│  │ Review Approval Files│──┼───▶│  │    MCP SERVERS          │   │
│  │ Move: Pending→Approved│  │    │  │  ┌──────┐ ┌──────────┐  │   │
│  └──────────────────────┘  │    │  │  │Email │ │ Browser  │  │   │
│                            │    │  │  │ MCP  │ │   MCP    │  │   │
└────────────────────────────┘    │  │  └──┬───┘ └────┬─────┘  │   │
                                  │  └─────┼──────────┼────────┘   │
                                  └────────┼──────────┼────────────┘
                                           │          │
                                           ▼          ▼
                                  ┌────────────────────────────────┐
                                  │     EXTERNAL ACTIONS           │
                                  │  Send Email │ Make Payment     │
                                  │  Post Social│ Update Odoo      │
                                  └────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    SUPPORT SYSTEMS                              │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────┐   │
│  │Audit Logger    │  │Error Recovery  │  │Scheduler        │   │
│  │- JSON logs     │  │- Retry w/      │  │- Daily briefing │   │
│  │- Metrics       │  │  backoff       │  │- Weekly audit   │   │
│  │- Export        │  │- Circuit       │  │- Cron/Task      │   │
│  │                │  │  breakers      │  │  Scheduler      │   │
│  └────────────────┘  └────────────────┘  └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Perception Layer (Watchers)

| Watcher | Technology | Interval | Purpose |
|---------|------------|----------|---------|
| Gmail Watcher | Google API (OAuth2) | 120s | Monitor unread/important emails |
| WhatsApp Watcher | Playwright | 60s | Detect urgent keywords |
| File System Watcher | Python pathlib | 30s | Monitor Inbox folder |
| Social Media Watchers | REST APIs | On-demand | LinkedIn, Twitter, Facebook, Instagram |

**Pattern:** All watchers inherit from `BaseWatcher` and follow the same structure:
1. Poll for new items
2. Create action files in `Needs_Action/`
3. Log processed items to prevent duplicates

### 2. Reasoning Layer (Qwen Code)

**Ralph Wiggum Loop Pattern:**
```python
while not task_complete:
    qwen_output = qwen.process(prompt)
    if "<promise>TASK_COMPLETE</promise>" in qwen_output:
        break
    if iteration >= max_iterations:
        raise MaxIterationsExceeded()
    prompt = create_next_prompt(qwen_output)
    iteration += 1
```

**Completion Detection:**
- Promise-based: `<promise>TASK_COMPLETE</promise>`
- File movement: All `Needs_Action/` files moved to `Done/`

### 3. Action Layer (MCP Servers)

| MCP Server | Purpose | Transport |
|------------|---------|-----------|
| Playwright MCP | Browser automation | HTTP (port 8808) |
| Email MCP | Send emails | stdio |
| Odoo MCP | Accounting actions | HTTP (JSON-RPC) |
| Social MCP | Post to social media | HTTP (REST) |

### 4. Memory Layer (Obsidian Vault)

**Folder Structure:**
```
Vault/
├── Dashboard.md              # Real-time summary
├── Company_Handbook.md       # Rules of engagement
├── Business_Goals.md         # Objectives & metrics
├── Inbox/                    # Raw incoming items
├── Needs_Action/             # Items requiring processing
├── In_Progress/<agent>/      # Claimed tasks (claim-by-move)
├── Pending_Approval/         # Awaiting human approval
├── Approved/                 # Approved actions (triggers execution)
├── Rejected/                 # Rejected actions
├── Done/                     # Completed tasks
├── Plans/                    # Generated plans + Ralph state
├── Briefings/                # CEO briefings
├── Accounting/               # Transaction logs
└── Logs/
    ├── Audit/                # Comprehensive audit logs
    ├── Errors/               # Error logs
    └── Recovery/             # Recovery logs
```

**Claim-by-Move Pattern:**
- First agent to move file from `Needs_Action/` to `In_Progress/<agent>/` owns it
- Other agents ignore files in `In_Progress/`
- Prevents double-processing

### 5. Human-in-the-Loop (HITL)

**Workflow:**
1. AI creates approval request in `Pending_Approval/`
2. Human reviews and moves to `Approved/` or `Rejected/`
3. Approval processor executes approved actions
4. Result logged, file moved to `Done/`

**Approval Thresholds (configurable in Company_Handbook.md):**
- Payments > $500: Require approval
- Social media posts: Always require approval
- Emails to new contacts: Require approval
- Recurring payments < $50: Auto-approve

### 6. Error Recovery

**Strategies:**
- **Retry with Exponential Backoff:** For transient errors
- **Circuit Breaker Pattern:** Prevent cascading failures
- **Graceful Degradation:** Fallback values/functions
- **Error Categorization:** Retryable vs Non-retryable

**Example:**
```python
@recovery.retry(max_attempts=3, backoff_seconds=2)
@recovery.circuit_breaker('gmail_api', failure_threshold=5)
@recovery.graceful_degradation(fallback='Demo mode')
def send_email():
    # May fail, will retry, circuit break, or degrade
    pass
```

### 7. Audit Logging

**Comprehensive Logging:**
- Every action logged to `Logs/Audit/audit_YYYY-MM-DD.json`
- Errors logged to `Logs/Errors/errors_YYYY-MM-DD.json`
- Metrics tracked in `Logs/Audit/metrics.json`

**Log Entry Schema:**
```json
{
  "action_id": "abc123",
  "timestamp": "2026-03-23T10:30:00Z",
  "action_type": "email_send",
  "actor": "ai_employee",
  "target": "client@example.com",
  "parameters": {"subject": "Invoice #123"},
  "result": "success",
  "approval_status": "approved",
  "approved_by": "human",
  "duration_ms": 150
}
```

### 8. CEO Briefing Generation

**Weekly Briefing Includes:**
- Revenue analysis (vs. targets)
- Task completion summary
- Bottleneck identification
- Subscription audit
- Proactive recommendations

**Generated by:** `ceo_briefing_generator.py`  
**Schedule:** Every Sunday night (or on-demand)

## Data Flow Examples

### Example 1: Email Processing

1. Gmail Watcher detects new email → Creates `EMAIL_*.md` in `Needs_Action/`
2. Ralph Wiggum Loop processes file:
   - Reads email content
   - Determines reply needed
   - Creates draft reply
   - Creates approval request in `Pending_Approval/`
3. Human moves file to `Approved/`
4. Approval Processor sends email via MCP
5. File moved to `Done/`, audit log updated

### Example 2: Social Media Posting

1. AI generates post idea from `Business_Goals.md`
2. Creates approval request in `Pending_Approval/`
3. Human reviews and approves (moves to `Approved/`)
4. Platform-specific poster executes:
   - LinkedIn: Posts via API
   - Twitter: Posts tweet
   - Facebook/Instagram: Posts to both
5. Engagement tracked, logged to audit

### Example 3: Payment Processing (Odoo)

1. Invoice request detected → Creates Odoo action request
2. Human approves (amount > $500 threshold)
3. Odoo Integration creates invoice via JSON-RPC
4. Invoice reference logged to `Accounting/`
5. Payment tracked, audit log updated

## Security Architecture

### Credential Management

- **Never commit:** `.env`, `credentials.json`, `token.json`
- **Environment variables:** For API keys
- **Local storage:** OAuth tokens in `watchers/credentials/` (gitignored)

### Permission Boundaries

| Action | Auto-Approve | Require Approval |
|--------|--------------|------------------|
| Email replies | Known contacts | New contacts, bulk |
| Payments | < $50 recurring | New payees, > $100 |
| Social media | Scheduled posts | Replies, DMs |
| File operations | Create, read | Delete, move outside vault |

### Audit Trail

- All actions logged with timestamp, actor, target
- 90-day retention (configurable)
- Export capability for compliance

## Deployment Options

### Local Deployment (Default)

- Runs on user's machine
- All data local
- Full control

### Cloud Deployment (Platinum Tier)

- VM deployment (Oracle Cloud Free Tier, AWS, etc.)
- Always-on watchers
- Cloud/Local split:
  - Cloud: Email triage, draft replies, social drafts
  - Local: Approvals, WhatsApp, payments, final send

## Monitoring & Health

### Health Checks

```bash
# Verify MCP server
python .qwen/skills/browsing-with-playwright/scripts/verify.py

# Check system status
python orchestrator.py . status

# View error summary
python error_recovery.py . --summary
```

### Metrics Tracked

- Total actions (by type, by result)
- Success rate
- Error count (by type, by service)
- Circuit breaker states
- Ralph loop iterations

## Extensibility

### Adding New Watchers

1. Inherit from `BaseWatcher`
2. Implement `check_for_updates()` and `create_action_file()`
3. Add to orchestrator

### Adding New MCP Servers

1. Create MCP server (Node.js or Python)
2. Configure in `~/.config/claude-code/mcp.json`
3. Add action handler in `approval_processor.py`

### Adding New Social Platforms

1. Create `platform_poster.py` in `watchers/`
2. Implement `post()`, `create_approval_request()`, `process_approved_posts()`
3. Update `scheduler.py` for integration

---

*Architecture documentation for AI Employee Gold Tier v0.1*  
*For implementation details, see individual module docstrings*
