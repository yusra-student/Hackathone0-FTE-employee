#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Silver Tier Verification Script

Verifies all Silver Tier requirements are met:
1. Obsidian vault with Dashboard.md, Company_Handbook.md, Business_Goals.md
2. Two or more Watcher scripts (Gmail, WhatsApp, File System)
3. Claude reasoning loop that creates Plan.md files
4. One working MCP server for external action
5. Human-in-the-loop approval workflow
6. Basic scheduling via cron or Task Scheduler
7. LinkedIn auto-posting capability
"""

import os
import sys
from pathlib import Path


class SilverTierVerifier:
    """Verifies Silver Tier requirements."""

    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path).resolve()
        self.checks = []
        self.passed = 0
        self.failed = 0

    def check(self, name: str, condition: bool, details: str = ""):
        """Record a check result."""
        status = "✓" if condition else "✗"
        result = f"{status} {name}"
        if details:
            result += f" - {details}"
        self.checks.append(result)

        if condition:
            self.passed += 1
        else:
            self.failed += 1

    def verify_vault_structure(self):
        """Check 1: Verify vault structure."""
        print("\n1. Checking Vault Structure...")

        # Required files
        required_files = [
            'Dashboard.md',
            'Company_Handbook.md',
            'Business_Goals.md'
        ]

        for filename in required_files:
            filepath = self.vault_path / filename
            exists = filepath.exists()
            self.check(f"{filename} exists", exists)

        # Required folders
        required_folders = [
            'Inbox',
            'Needs_Action',
            'In_Progress',
            'Pending_Approval',
            'Approved',
            'Rejected',
            'Done',
            'Plans',
            'Briefings',
            'Accounting',
            'Logs'
        ]

        for folder in required_folders:
            folderpath = self.vault_path / folder
            exists = folderpath.exists()
            self.check(f"{folder}/ folder exists", exists)

    def verify_watchers(self):
        """Check 2: Verify watcher scripts."""
        print("\n2. Checking Watcher Scripts...")

        watchers_dir = self.vault_path / 'watchers'

        if not watchers_dir.exists():
            self.check("Watchers directory exists", False)
            return

        self.check("Watchers directory exists", True)

        # Required watchers
        required_watchers = [
            ('gmail_watcher.py', 'Gmail Watcher'),
            ('whatsapp_watcher.py', 'WhatsApp Watcher'),
            ('filesystem_watcher.py', 'File System Watcher')
        ]

        watcher_count = 0
        for filename, name in required_watchers:
            filepath = watchers_dir / filename
            exists = filepath.exists()
            if exists:
                watcher_count += 1
            self.check(f"{name} implemented", exists)

        # Silver tier requires 2+ watchers
        self.check("2+ watchers implemented (Silver requirement)", watcher_count >= 2,
                  f"{watcher_count} watchers found")

    def verify_plan_generator(self):
        """Check 3: Verify Plan.md generation logic."""
        print("\n3. Checking Plan Generation...")

        plan_generator = self.vault_path / 'plan_generator.py'
        exists = plan_generator.exists()
        self.check("Plan Generator implemented", exists)

        if exists:
            # Check for key functions
            try:
                content = plan_generator.read_text(encoding='utf-8')
            except:
                content = plan_generator.read_text(encoding='latin-1')
            
            has_generate = 'generate_plan' in content
            has_task_type = 'determine_task_type' in content
            has_priority = 'determine_priority' in content

            self.check("Plan generation logic", has_generate)
            self.check("Task type detection", has_task_type)
            self.check("Priority assignment", has_priority)

    def verify_mcp_server(self):
        """Check 4: Verify MCP server setup."""
        print("\n4. Checking MCP Server Setup...")

        # Check for Playwright MCP scripts
        mcp_scripts_dir = Path(self.vault_path).parent / '.qwen' / 'skills' / 'browsing-with-playwright' / 'scripts'

        if not mcp_scripts_dir.exists():
            # Try alternative path
            mcp_scripts_dir = Path(self.vault_path).parent.parent / '.qwen' / 'skills' / 'browsing-with-playwright' / 'scripts'

        if mcp_scripts_dir.exists():
            self.check("MCP scripts directory exists", True)

            # Check for key scripts
            scripts = [
                ('start-server.bat', 'Windows start script'),
                ('stop-server.bat', 'Windows stop script'),
                ('verify.py', 'Verification script'),
                ('mcp-client.py', 'MCP client')
            ]

            for filename, name in scripts:
                filepath = mcp_scripts_dir / filename
                exists = filepath.exists()
                self.check(f"{name} exists", exists)
        else:
            self.check("MCP scripts directory exists", False)

    def verify_approval_workflow(self):
        """Check 5: Verify Human-in-the-Loop approval workflow."""
        print("\n5. Checking Approval Workflow...")

        approval_processor = self.vault_path / 'approval_processor.py'
        exists = approval_processor.exists()
        self.check("Approval Processor implemented", exists)

        if exists:
            try:
                content = approval_processor.read_text(encoding='utf-8')
            except:
                content = approval_processor.read_text(encoding='latin-1')
            has_execute = 'execute_action' in content
            has_parse = 'parse_approval_file' in content
            has_linkedin = '_execute_linkedin_post' in content

            self.check("Action execution logic", has_execute)
            self.check("File parsing logic", has_parse)
            self.check("LinkedIn post support", has_linkedin)

        # Check folders exist
        pending_approval = self.vault_path / 'Pending_Approval'
        approved = self.vault_path / 'Approved'
        rejected = self.vault_path / 'Rejected'

        self.check("Pending_Approval folder exists", pending_approval.exists())
        self.check("Approved folder exists", approved.exists())
        self.check("Rejected folder exists", rejected.exists())

    def verify_scheduler(self):
        """Check 6: Verify scheduling capability."""
        print("\n6. Checking Scheduling...")

        scheduler = self.vault_path / 'scheduler.py'
        exists = scheduler.exists()
        self.check("Scheduler implemented", exists)

        if exists:
            try:
                content = scheduler.read_text(encoding='utf-8')
            except:
                content = scheduler.read_text(encoding='latin-1')
            has_daily = 'daily-briefing' in content
            has_weekly = 'weekly-audit' in content
            has_process = 'process-pending' in content

            self.check("Daily briefing task", has_daily)
            self.check("Weekly audit task", has_weekly)
            self.check("Process pending task", has_process)

        # Check for Windows scheduler setup
        win_scheduler = self.vault_path / 'setup_windows_scheduler.bat'
        self.check("Windows Task Scheduler setup", win_scheduler.exists())

    def verify_linkedin_posting(self):
        """Check 7: Verify LinkedIn auto-posting capability."""
        print("\n7. Checking LinkedIn Auto-Posting...")

        linkedin_poster = self.vault_path / 'watchers' / 'linkedin_poster.py'
        exists = linkedin_poster.exists()
        self.check("LinkedIn Poster implemented", exists)

        if exists:
            try:
                content = linkedin_poster.read_text(encoding='utf-8')
            except:
                content = linkedin_poster.read_text(encoding='latin-1')
            has_post = 'post_text' in content
            has_approval = 'create_approval_request' in content
            has_process = 'process_approved_posts' in content

            self.check("Post creation logic", has_post)
            self.check("Approval request creation", has_approval)
            self.check("Approved post processing", has_process)

    def verify_orchestrator(self):
        """Check 8: Verify orchestrator master process."""
        print("\n8. Checking Orchestrator...")

        orchestrator = self.vault_path / 'orchestrator.py'
        exists = orchestrator.exists()
        self.check("Orchestrator implemented", exists)

        if exists:
            try:
                content = orchestrator.read_text(encoding='utf-8')
            except:
                content = orchestrator.read_text(encoding='latin-1')
            has_start = 'start_watcher' in content
            has_monitor = 'check_watcher_health' in content or 'watcher_process' in content
            has_auto = 'auto_process' in content

            self.check("Watcher start logic", has_start)
            self.check("Health monitoring", has_monitor)
            self.check("Auto-process mode", has_auto)

    def verify_agent_skills(self):
        """Check 9: Verify Agent Skills documentation."""
        print("\n9. Checking Agent Skills Documentation...")

        # Check for skill documentation
        skill_path = Path(self.vault_path).parent / '.qwen' / 'skills' / 'ai-employee' / 'SKILL.md'

        if not skill_path.exists():
            skill_path = Path(self.vault_path).parent.parent / '.qwen' / 'skills' / 'ai-employee' / 'SKILL.md'

        exists = skill_path.exists()
        self.check("AI Employee SKILL.md exists", exists)

        if exists:
            try:
                content = skill_path.read_text(encoding='utf-8')
            except:
                content = skill_path.read_text(encoding='latin-1')
            has_quickstart = 'Quick Start' in content or 'quick start' in content.lower()
            has_usage = 'Usage' in content or 'usage' in content
            has_examples = 'Example' in content or 'example' in content

            self.check("Quick Start section", has_quickstart)
            self.check("Usage examples", has_usage)
            self.check("Code examples", has_examples)

    def verify_requirements_file(self):
        """Check 10: Verify dependencies file."""
        print("\n10. Checking Dependencies...")

        requirements = self.vault_path / 'watchers' / 'requirements.txt'
        exists = requirements.exists()
        self.check("requirements.txt exists", exists)

        if exists:
            try:
                content = requirements.read_text(encoding='utf-8')
            except:
                content = requirements.read_text(encoding='latin-1')
            has_google = 'google-api-python-client' in content
            has_playwright = 'playwright' in content

            self.check("Gmail dependencies", has_google)
            self.check("Playwright dependencies", has_playwright)

    def run_all_checks(self):
        """Run all verification checks."""
        print("=" * 60)
        print("Silver Tier Verification")
        print("=" * 60)
        print(f"Vault Path: {self.vault_path}")

        self.verify_vault_structure()
        self.verify_watchers()
        self.verify_plan_generator()
        self.verify_mcp_server()
        self.verify_approval_workflow()
        self.verify_scheduler()
        self.verify_linkedin_posting()
        self.verify_orchestrator()
        self.verify_agent_skills()
        self.verify_requirements_file()

        # Print results
        print("\n" + "=" * 60)
        print("Verification Results")
        print("=" * 60)

        for check in self.checks:
            print(check)

        print("\n" + "=" * 60)
        print(f"Passed: {self.passed}/{self.passed + self.failed}")
        print(f"Failed: {self.failed}/{self.passed + self.failed}")

        if self.failed == 0:
            print("\n✓ Silver Tier: COMPLETE")
            print("All requirements met!")
            return True
        else:
            print(f"\n⚠ Silver Tier: INCOMPLETE")
            print(f"{self.failed} requirement(s) not met")
            return False


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('Silver Tier Verification Script')
        print('=' * 60)
        print('Usage: python verify_silver_tier.py <vault_path>')
        print('Example: python verify_silver_tier.py ./AI_Employee_Vault')
        sys.exit(1)

    vault_path = sys.argv[1]

    if not Path(vault_path).exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    verifier = SilverTierVerifier(vault_path)
    success = verifier.run_all_checks()

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
