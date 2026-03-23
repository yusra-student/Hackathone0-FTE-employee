# AI Employee (Digital FTE) - Silver Tier

**Autonomous agent for managing personal and business affairs 24/7**

This is a complete implementation of the **Silver Tier** requirements for the Personal AI Employee Hackathon.

## Features Implemented

### ✅ Silver Tier Requirements

1. **Obsidian Vault Foundation**
   - Dashboard.md with real-time summary
   - Company_Handbook.md with rules of engagement
   - Business_Goals.md with Q1/Q2 objectives
   - Complete folder structure

2. **Multiple Watchers (3 implemented)**
   - Gmail Watcher (monitors unread/important emails)
   - WhatsApp Watcher (Playwright-based, keyword detection)
   - File System Watcher (monitors Inbox folder)

3. **Plan Generation**
   - Automatic Plan.md creation for tasks
   - Task type detection (email, whatsapp, payment, social)
   - Priority assignment
   - Approval requirement analysis

4. **MCP Server Integration**
   - Playwright MCP setup scripts (Windows/Linux)
   - Browser automation capabilities
   - HTTP and stdio transport support

5. **Human-in-the-Loop Approval**
   - Approval workflow processor
   - Pending_Approval → Approved → Done flow
   - Support for payments, social posts, emails

6. **Scheduling**
   - Daily briefing generation (8 AM)
   - Weekly audit (Sunday 7 AM)
   - Windows Task Scheduler setup script
   - Cron examples for Linux/Mac

7. **LinkedIn Auto-Posting**
   - Draft creation with approval
   - Direct posting capability
   - Post idea generation
   - Engagement tracking (placeholder)

8. **Agent Skills Documentation**
   - Complete SKILL.md for Qwen Code
   - Usage examples
   - Troubleshooting guide

## Quick Start

### 1. Install Dependencies

```bash
cd AI_Employee_Vault

# Install Python dependencies
pip install -r watchers/requirements.txt

# Install Playwright browsers
playwright install
```

### 2. Configure Services

#### Gmail Setup
1. Go to [Gmail API Quickstart](https://developers.google.com/gmail/api/quickstart/python)
2. Download `credentials.json`
3. Place in `watchers/credentials/`
4. First run will open browser for OAuth

#### LinkedIn Setup
1. Create app at [LinkedIn Developers](https://www.linkedin.com/developers/apps)
2. Get Client ID and Secret
3. Create `.env` file:
```env
LINKEDIN_CLIENT_ID=your_client_id
LINKEDIN_CLIENT_SECRET=your_client_secret
LINKEDIN_ACCESS_TOKEN=your_access_token
LINKEDIN_PERSON_URN=urn:li:person:ABC123
```

### 3. Start the System

```bash
# Option A: Start orchestrator (runs all watchers)
python orchestrator.py . --auto

# Option B: Start individual watchers
python watchers/gmail_watcher.py . --interval 120
python watchers/whatsapp_watcher.py . --interval 60
python watchers/filesystem_watcher.py . --interval 30

# Option C: Start approval processor
python approval_processor.py . --interval 30
```

### 4. Set Up Scheduling (Windows)

```batch
# Run as Administrator
setup_windows_scheduler.bat
```

This creates:
- Daily Briefing task (8:00 AM)
- Weekly Audit task (Sunday 7:00 AM)
- Process Pending task (every 2 hours)

### 5. Set Up Scheduling (Linux/Mac)

```bash
crontab -e

# Add these lines:
0 8 * * * python /path/to/scheduler.py /path/to/vault --task daily-briefing
0 7 * * 0 python /path/to/scheduler.py /path/to/vault --task weekly-audit
*/2 * * * * python /path/to/scheduler.py /path/to/vault --task process-pending
```

## Folder Structure

```
AI_Employee_Vault/
├── Dashboard.md              # Real-time summary
├── Company_Handbook.md       # Rules of engagement
├── Business_Goals.md         # Q1/Q2 objectives
├── orchestrator.py           # Master process
├── approval_processor.py     # HITL workflow
├── plan_generator.py         # Plan creation
├── scheduler.py              # Scheduled tasks
├── setup_windows_scheduler.bat
│
├── watchers/
│   ├── base_watcher.py       # Base class
│   ├── gmail_watcher.py      # Gmail monitor
│   ├── whatsapp_watcher.py   # WhatsApp monitor
│   ├── filesystem_watcher.py # File monitor
│   ├── linkedin_poster.py    # LinkedIn poster
│   └── requirements.txt
│
├── Inbox/                    # Raw incoming items
├── Needs_Action/             # Items requiring processing
├── In_Progress/<agent>/      # Claimed tasks
├── Pending_Approval/         # Awaiting human approval
├── Approved/                 # Approved actions
├── Rejected/                 # Rejected actions
├── Done/                     # Completed tasks
├── Plans/                    # Generated plans
├── Briefings/                # CEO briefings
├── Accounting/               # Transaction logs
└── Logs/                     # Audit logs
```

## Usage Examples

### Process Email

1. Gmail Watcher detects new email
2. Creates `EMAIL_*.md` in `Needs_Action/`
3. Run plan generator: `python plan_generator.py .`
4. AI creates plan and processes email
5. If reply needed, creates approval request
6. Human approves → Email sent → Moved to Done

### Post to LinkedIn

```bash
# Create draft post
python watchers/linkedin_poster.py create-draft -m "Excited to share our latest project!"

# Review in Pending_Approval folder
# Move to Approved when ready

# Process approved posts
python watchers/linkedin_poster.py process-approved
```

### Generate Daily Briefing

```bash
# Manual run
python scheduler.py . --task daily-briefing

# Or wait for scheduled task (8 AM daily)
```

### Check System Status

```bash
# View folder counts
python orchestrator.py . status

# Verify MCP server
python .qwen/skills/browsing-with-playwright/scripts/verify.py
```

## Company Handbook Rules

Default rules (customize in `Company_Handbook.md`):

| Rule | Threshold |
|------|-----------|
| Payment approval | > $500 |
| Auto-approve recurring | < $50 |
| Response time target | 24 hours |
| Urgent keywords | urgent, asap, emergency, help |

## Security

- **Credentials**: Stored in `.env` (never commit)
- **OAuth tokens**: Saved to `watchers/credentials/` (gitignored)
- **Session data**: Local only (WhatsApp, Gmail)
- **Audit logs**: All actions logged to `Logs/`

## Troubleshooting

### Gmail Watcher Not Working

1. Check `credentials.json` exists in `watchers/credentials/`
2. Run manually: `python watchers/gmail_watcher.py .`
3. Follow OAuth browser prompt
4. Check logs in `Logs/`

### WhatsApp Session Expired

1. Delete `watchers/whatsapp_session/` folder
2. Restart watcher
3. Scan QR code again

### LinkedIn API Errors

1. Check access token is valid
2. Verify app permissions (w_member_social)
3. Refresh token if expired

### MCP Server Issues

```bash
# Windows
.qwen\skills\browsing-with-playwright\scripts\start-server.bat

# Linux/Mac
bash .qwen/skills/browsing-with-playwright/scripts/start-server.sh

# Verify
python .qwen/skills/browsing-with-playwright/scripts/verify.py
```

## Silver Tier Verification

Run the verification script:

```bash
python verify_silver_tier.py
```

Expected output:
```
✓ Vault structure complete
✓ Gmail Watcher implemented
✓ WhatsApp Watcher implemented
✓ File System Watcher implemented
✓ Orchestrator implemented
✓ Approval Processor implemented
✓ Plan Generator implemented
✓ Scheduler implemented
✓ LinkedIn Poster implemented
✓ Agent Skills documented

Silver Tier: COMPLETE
```

## Next Steps (Gold Tier)

To upgrade to Gold Tier:

1. **Odoo ERP Integration**
   - Self-host Odoo Community
   - Create MCP server for Odoo APIs
   - Integrate accounting

2. **Social Media Expansion**
   - Facebook integration
   - Instagram integration
   - Twitter (X) integration

3. **Advanced Features**
   - Ralph Wiggum loop (autonomous completion)
   - Weekly CEO Briefing generation
   - Comprehensive audit logging
   - Error recovery systems

4. **Cloud Deployment**
   - Deploy to VM (Oracle Cloud Free Tier)
   - 24/7 always-on operation
   - Health monitoring

## Resources

- [Hackathon Blueprint](../Personal%20AI%20Employee%20Hackathon%200_%20Building%20Autonomous%20FTEs%20in%202026.md)
- [Qwen Code Documentation](https://github.com/anthropics/qwen-code)
- [MCP Servers](https://github.com/modelcontextprotocol)
- [Playwright](https://playwright.dev/)
- [Gmail API](https://developers.google.com/gmail/api)
- [LinkedIn API](https://www.linkedin.com/developers)

## License

This is a hackathon project for educational purposes.

---

*AI Employee v0.1 (Silver Tier)*  
*Built with Qwen Code, Obsidian, and MCP Servers*
