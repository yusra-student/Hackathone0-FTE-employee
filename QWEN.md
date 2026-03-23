# Project Context: Personal AI Employee (Digital FTE)

## Project Overview

This repository is a **hackathon project** for building a **Personal AI Employee** (Digital FTE - Full-Time Equivalent). The project creates an autonomous AI agent that manages personal and business affairs 24/7 using:

- **Qwen Code** as the reasoning engine
- **Obsidian** as the knowledge base/dashboard (local Markdown)
- **Python "Watcher" scripts** for monitoring Gmail, WhatsApp, filesystems
- **MCP (Model Context Protocol) servers** for external actions (browser automation, email, payments)

The architecture follows a **local-first, agent-driven, human-in-the-loop** design pattern.

## Key Concepts

### Digital FTE Value Proposition

| Feature | Human FTE | Digital FTE |
|---------|-----------|-------------|
| Availability | 40 hours/week | 168 hours/week (24/7) |
| Monthly Cost | $4,000-$8,000+ | $500-$2,000 |
| Ramp-up Time | 3-6 months | Instant (via SKILL.md) |
| Annual Hours | ~2,000 hours | ~8,760 hours |

### Architecture Layers

1. **Perception (Watchers)**: Python scripts monitoring Gmail, WhatsApp, filesystems
2. **Reasoning (Qwen Code)**: Reads tasks, creates plans, decides actions
3. **Action (MCP Servers)**: Executes external actions (send email, browser automation, payments)
4. **Memory (Obsidian)**: Dashboard.md, Company_Handbook.md, task folders

### Key Patterns

- **Ralph Wiggum Loop**: A Stop hook pattern that keeps Qwen iterating until tasks are complete
- **Human-in-the-Loop (HITL)**: Sensitive actions require approval via file movement (`/Pending_Approval` → `/Approved`)
- **Claim-by-Move**: Agents claim tasks by moving files to `/In_Progress/<agent>/`

## Directory Structure

```
Hackathone0-FTE-employee/
├── .qwen/skills/              # Qwen Code skills (agent capabilities)
│   └── browsing-with-playwright/
│       ├── SKILL.md           # Skill documentation
│       ├── references/
│       │   └── playwright-tools.md  # MCP tool schemas
│       └── scripts/
│           ├── mcp-client.py  # Universal MCP client (HTTP/stdio)
│           ├── start-server.sh
│           ├── stop-server.sh
│           └── verify.py
├── .gitattributes             # Git text normalization
├── skills-lock.json           # Skill version tracking
└── Personal AI Employee Hackathon 0_....md  # Full hackathon blueprint
```

## Obsidian Vault Structure (To Be Created)

```
Vault/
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
├── Briefings/                # CEO briefings (auto-generated)
└── Accounting/
    └── Current_Month.md      # Transaction log
```

## Building and Running

### Prerequisites

| Component | Version | Purpose |
|-----------|---------|---------|
| Qwen Code | Active subscription | Reasoning engine |
| Obsidian | v1.10.6+ | Knowledge base/GUI |
| Python | 3.13+ | Watcher scripts |
| Node.js | v24+ LTS | MCP servers |
| GitHub Desktop | Latest | Version control |

### MCP Server Setup (Playwright Example)

```bash
# Start Playwright MCP server
bash .qwen/skills/browsing-with-playwright/scripts/start-server.sh

# Verify server is running
python .qwen/skills/browsing-with-playwright/scripts/verify.py

# Stop server (closes browser first)
bash .qwen/skills/browsing-with-playwright/scripts/stop-server.sh
```

### MCP Client Usage

```bash
# List available tools
python mcp-client.py list -u http://localhost:8808

# Call a tool
python mcp-client.py call -u http://localhost:8808 -t browser_navigate \
  -p '{"url": "https://example.com"}'

# Take a browser snapshot
python mcp-client.py call -u http://localhost:8808 -t browser_snapshot -p '{}'

# Click an element
python mcp-client.py call -u http://localhost:8808 -t browser_click \
  -p '{"element": "Submit button", "ref": "e42"}'
```

### Ralph Wiggum Loop (Persistence Pattern)

```bash
# Start autonomous task loop
/ralph-loop "Process all files in /Needs_Action, move to /Done when complete" \
  --completion-promise "TASK_COMPLETE" \
  --max-iterations 10
```

## Development Conventions

### File Naming

- Action files: `<TYPE>_<ID>_<DATE>.md` (e.g., `EMAIL_msg123_2026-01-07.md`)
- Approval files: `APPROVAL_REQUIRED_<Description>_<DATE>.md`
- Briefings: `<DATE>_<Day>_Briefing.md` (e.g., `2026-01-06_Monday_Briefing.md`)

### Frontmatter Schema

All Markdown files use YAML frontmatter for metadata:

```yaml
---
type: email/approval_request/file_drop/etc.
from/sender: ...
subject: ...
received/created: ISO8601 timestamp
priority: high/medium/low
status: pending/in_progress/completed
---
```

### Human-in-the-Loop Pattern

For sensitive actions (payments, sending emails):

1. Qwen creates approval request in `/Pending_Approval/`
2. User reviews and moves file to `/Approved/` or `/Rejected/`
3. Orchestrator detects approved files and triggers MCP action
4. Result logged, task moved to `/Done/`

## Available MCP Tools (Playwright)

| Category | Tools |
|----------|-------|
| Navigation | `browser_navigate`, `browser_navigate_back` |
| Snapshots | `browser_snapshot`, `browser_take_screenshot` |
| Interaction | `browser_click`, `browser_type`, `browser_fill_form`, `browser_hover` |
| Dropdowns | `browser_select_option` |
| Wait/Execute | `browser_wait_for`, `browser_evaluate`, `browser_run_code` |
| Utilities | `browser_tabs`, `browser_console_messages`, `browser_network_requests` |

## Testing Practices

- **Watcher Scripts**: Test with mock data before deploying
- **MCP Integration**: Use `verify.py` before browser operations
- **Approval Workflow**: Test with non-sensitive actions first
- **Ralph Loop**: Set `--max-iterations` to prevent infinite loops

## Common Workflows

### Email Triage
1. Gmail Watcher detects unread important email
2. Creates `EMAIL_<id>.md` in `/Needs_Action/`
3. Qwen reads, drafts reply, saves to `/Pending_Approval/`
4. User approves → MCP sends email

### Social Media Posting
1. Qwen drafts post based on Business_Goals.md
2. Saves to `/Pending_Approval/POST_<platform>_<date>.md`
3. User approves → Playwright MCP posts to LinkedIn/Twitter

### Weekly CEO Briefing
1. Scheduled trigger (cron/Task Scheduler) every Sunday 7 AM
2. Qwen reads Business_Goals.md, Done/, Accounting/
3. Generates `Briefings/<date>_Briefing.md` with:
   - Revenue summary
   - Completed tasks
   - Bottlenecks identified
   - Proactive suggestions

## Security Rules

- **Secrets never sync**: `.env`, tokens, WhatsApp sessions stay local
- **Cloud owns drafts only**: Email/social drafts require Local approval
- **Single-writer rule**: Only Local writes Dashboard.md
- **Claim-by-move**: Prevents double-processing of tasks

## Hackathon Tiers

| Tier | Requirements | Estimated Time |
|------|--------------|----------------|
| **Bronze** | Obsidian vault, 1 Watcher, basic folder structure | 8-12 hours |
| **Silver** | 2+ Watchers, Plan.md generation, 1 MCP server, HITL workflow | 20-30 hours |
| **Gold** | Full integration, Odoo MCP, multiple MCPs, Ralph loop, audit logging | 40+ hours |
| **Platinum** | Cloud deployment, work-zone specialization, Odoo on VM, A2A upgrade | 60+ hours |

## References

- [Qwen Code Documentation](https://github.com/anthropics/qwen-code)
- [Ralph Wiggum Pattern](https://github.com/anthropics/qwen-code/tree/main/.qwen/plugins/ralph-wiggum)
- [MCP Server Documentation](https://github.com/modelcontextprotocol)
- Full blueprint: `Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md`
