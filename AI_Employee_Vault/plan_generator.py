#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Plan Generator - Creates structured Plan.md files for tasks.

This script:
1. Reads items from /Needs_Action folder
2. Analyzes task type and complexity
3. Creates structured Plan.md files with checkboxes
4. Moves tasks to /In_Progress when claimed

Usage:
    python plan_generator.py /path/to/AI_Employee_Vault
"""

import os
import sys
import re
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Tuple


class PlanGenerator:
    """Generates structured plans for tasks."""

    def __init__(self, vault_path: str):
        """
        Initialize the plan generator.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path).resolve()
        self.needs_action = self.vault_path / 'Needs_Action'
        self.in_progress = self.vault_path / 'In_Progress'
        self.plans = self.vault_path / 'Plans'
        self.company_handbook = self.vault_path / 'Company_Handbook.md'
        self.business_goals = self.vault_path / 'Business_Goals.md'

        # Ensure folders exist
        for folder in [self.needs_action, self.in_progress, self.plans]:
            folder.mkdir(parents=True, exist_ok=True)

        # Load company rules
        self.company_rules = self._load_company_rules()

    def _load_company_rules(self) -> Dict[str, any]:
        """Load rules from Company_Handbook.md."""
        rules = {
            'payment_threshold': 500,
            'response_time_target': '24 hours',
            'urgent_keywords': ['urgent', 'asap', 'emergency', 'help'],
            'auto_approve_recurring': True,
            'auto_approve_threshold': 50
        }

        if self.company_handbook.exists():
            try:
                content = self.company_handbook.read_text()

                # Extract payment threshold
                match = re.search(r'Payment.*?\$(\d+)', content, re.IGNORECASE)
                if match:
                    rules['payment_threshold'] = int(match.group(1))

                # Extract response time
                match = re.search(r'Response.*?(\d+\s*hours)', content, re.IGNORECASE)
                if match:
                    rules['response_time_target'] = match.group(1)

            except Exception as e:
                print(f'Error loading company rules: {e}')

        return rules

    def check_needs_action(self) -> List[Path]:
        """
        Check for unprocessed files in Needs_Action.

        Returns:
            List of file paths to process
        """
        if not self.needs_action.exists():
            return []

        files = []
        for filepath in self.needs_action.glob('*.md'):
            # Skip files already being processed
            if not self._is_claimed(filepath):
                files.append(filepath)

        return files

    def _is_claimed(self, filepath: Path) -> bool:
        """Check if a file has been claimed by an agent."""
        # Check if file is in In_Progress folder
        in_progress_file = self.in_progress / filepath.name
        return in_progress_file.exists()

    def parse_action_file(self, filepath: Path) -> Optional[Dict]:
        """
        Parse an action file to extract metadata and content.

        Args:
            filepath: Path to the action file

        Returns:
            Dict with file metadata and content
        """
        try:
            content = filepath.read_text(encoding='utf-8')

            # Extract frontmatter
            if not content.startswith('---'):
                return None

            end_frontmatter = content.find('---', 3)
            if end_frontmatter == -1:
                return None

            frontmatter_text = content[4:end_frontmatter].strip()
            body = content[end_frontmatter + 3:].strip()

            # Parse YAML frontmatter (simple parser)
            metadata = {}
            for line in frontmatter_text.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip().strip('"\'')

                    # Handle boolean values
                    if value.lower() == 'true':
                        value = True
                    elif value.lower() == 'false':
                        value = False

                    metadata[key] = value

            return {
                'metadata': metadata,
                'body': body,
                'filepath': filepath,
                'filename': filepath.name
            }

        except Exception as e:
            print(f'Error parsing {filepath.name}: {e}')
            return None

    def determine_task_type(self, action_data: Dict) -> str:
        """
        Determine the type of task based on metadata and content.

        Args:
            action_data: Parsed action data

        Returns:
            Task type string
        """
        metadata = action_data.get('metadata', {})
        body = action_data.get('body', '').lower()

        # Check explicit type
        task_type = metadata.get('type', '')
        if task_type:
            return task_type

        # Infer from filename
        filename = action_data.get('filename', '').lower()
        if 'email' in filename:
            return 'email'
        elif 'whatsapp' in filename:
            return 'whatsapp'
        elif 'file' in filename:
            return 'file_review'
        elif 'payment' in filename:
            return 'payment'
        elif 'linkedin' in filename:
            return 'social_post'

        # Infer from content
        if 'invoice' in body or 'payment' in body:
            return 'payment'
        elif 'reply' in body or 'respond' in body:
            return 'email_reply'
        elif 'post' in body and ('linkedin' in body or 'social' in body):
            return 'social_post'

        return 'general'

    def determine_priority(self, action_data: Dict) -> str:
        """
        Determine task priority.

        Args:
            action_data: Parsed action data

        Returns:
            Priority string: 'high', 'medium', or 'low'
        """
        metadata = action_data.get('metadata', {})
        body = action_data.get('body', '').lower()

        # Check explicit priority
        priority = metadata.get('priority', '')
        if priority:
            return priority

        # Check for urgent keywords
        for keyword in self.company_rules['urgent_keywords']:
            if keyword in body:
                return 'high'

        # Check subject line
        subject = metadata.get('subject', '').lower()
        for keyword in self.company_rules['urgent_keywords']:
            if keyword in subject:
                return 'high'

        return 'medium'

    def generate_plan(self, action_data: Dict) -> Tuple[Path, str]:
        """
        Generate a structured plan for the task.

        Args:
            action_data: Parsed action data

        Returns:
            Tuple of (plan_filepath, plan_content)
        """
        task_type = self.determine_task_type(action_data)
        priority = self.determine_priority(action_data)
        metadata = action_data.get('metadata', {})

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        plan_id = f'PLAN_{timestamp}_{action_data["filename"][:-3]}'

        # Generate plan based on task type
        if task_type in ['email', 'email_reply']:
            plan_content = self._generate_email_plan(action_data, task_type)
        elif task_type == 'whatsapp':
            plan_content = self._generate_whatsapp_plan(action_data)
        elif task_type == 'payment':
            plan_content = self._generate_payment_plan(action_data)
        elif task_type == 'social_post':
            plan_content = self._generate_social_post_plan(action_data)
        elif task_type == 'file_review':
            plan_content = self._generate_file_review_plan(action_data)
        else:
            plan_content = self._generate_general_plan(action_data)

        # Add common sections
        plan_content = self._add_common_sections(plan_content, action_data, task_type, priority)

        plan_filepath = self.plans / f'{plan_id}.md'
        return plan_filepath, plan_content

    def _generate_email_plan(self, action_data: Dict, task_type: str) -> str:
        """Generate plan for email tasks."""
        metadata = action_data.get('metadata', {})
        from_email = metadata.get('from', 'Unknown')
        subject = metadata.get('subject', 'No Subject')

        return f'''# Email Processing Plan

## Objective
Process email from {from_email} regarding: {subject}

## Steps
- [ ] Read and understand email content
- [ ] Check sender in contacts
- [ ] Determine if reply is needed
- [ ] Draft reply following Company Handbook rules
- [ ] Review draft for accuracy
'''

    def _generate_whatsapp_plan(self, action_data: Dict) -> str:
        """Generate plan for WhatsApp messages."""
        metadata = action_data.get('metadata', {})
        from_contact = metadata.get('from', 'Unknown')
        keywords = metadata.get('keywords', 'urgent')

        return f'''# WhatsApp Message Processing Plan

## Objective
Process urgent WhatsApp message from {from_contact}

## Context
**Keywords Detected:** {keywords}

## Steps
- [ ] Read message content
- [ ] Assess urgency level
- [ ] Determine required action
- [ ] Draft response if needed
- [ ] Escalate if emergency
'''

    def _generate_payment_plan(self, action_data: Dict) -> str:
        """Generate plan for payment tasks."""
        metadata = action_data.get('metadata', {})
        amount = metadata.get('amount', '0')
        recipient = metadata.get('recipient', 'Unknown')

        requires_approval = float(str(amount).replace('$', '').replace(',', '')) > self.company_rules['payment_threshold']

        approval_step = '- [ ] Create approval request (amount > threshold)' if requires_approval else '- [ ] Verify payment details'

        return f'''# Payment Processing Plan

## Objective
Process payment to {recipient}

## Payment Details
**Amount:** {amount}
**Recipient:** {recipient}
**Requires Approval:** {"Yes" if requires_approval else "No"}

## Steps
- [ ] Verify invoice/receipt
- [ ] Check recipient in approved vendors
- [ ] {approval_step}
- [ ] Process payment via MCP
- [ ] Log transaction in Accounting
'''

    def _generate_social_post_plan(self, action_data: Dict) -> str:
        """Generate plan for social media posts."""
        return f'''# Social Media Post Plan

## Objective
Create and publish social media post

## Steps
- [ ] Review post content
- [ ] Check against Business_Goals alignment
- [ ] Optimize for engagement (hashtags, timing)
- [ ] Create approval request
- [ ] Upon approval, publish via LinkedIn MCP
- [ ] Track engagement metrics
'''

    def _generate_file_review_plan(self, action_data: Dict) -> str:
        """Generate plan for file review tasks."""
        metadata = action_data.get('metadata', {})
        original_name = metadata.get('original_name', 'Unknown')
        size = metadata.get('size_formatted', 'Unknown')

        return f'''# File Review Plan

## Objective
Review and process dropped file

## File Details
**Original Name:** {original_name}
**Size:** {size}

## Steps
- [ ] Open and review file content
- [ ] Determine file type and purpose
- [ ] Identify required actions
- [ ] Execute actions or create sub-tasks
- [ ] Archive or move to appropriate location
'''

    def _generate_general_plan(self, action_data: Dict) -> str:
        """Generate plan for general tasks."""
        return f'''# Task Processing Plan

## Objective
Process and complete this task

## Steps
- [ ] Read and understand task requirements
- [ ] Identify required resources
- [ ] Break down into sub-tasks if needed
- [ ] Execute tasks
- [ ] Verify completion
- [ ] Document outcomes
'''

    def _add_common_sections(self, plan_content: str, action_data: Dict, task_type: str, priority: str) -> str:
        """Add common sections to all plans."""
        metadata = action_data.get('metadata', {})

        # Add approval requirements section
        requires_approval = self._check_requires_approval(action_data, task_type)
        approval_section = '''
## Approval Requirements
'''
        if requires_approval:
            approval_section += '''
⚠️ **This task requires human approval before proceeding.**

- [ ] Create approval request in /Pending_Approval
- [ ] Wait for human approval
- [ ] Execute approved action
'''
        else:
            approval_section += '''
✓ This task can be executed autonomously.
'''

        # Add completion criteria
        completion_section = '''
## Completion Criteria
- [ ] All checkboxes above are complete
- [ ] Action logged in audit log
- [ ] Source file moved to /Done
- [ ] Dashboard.md updated
'''

        # Add metadata section
        metadata_section = f'''
## Task Metadata
- **Type:** {task_type}
- **Priority:** {priority}
- **Created:** {datetime.now().isoformat()}
- **Status:** pending
'''

        return plan_content + approval_section + completion_section + metadata_section

    def _check_requires_approval(self, action_data: Dict, task_type: str) -> bool:
        """Check if task requires human approval."""
        metadata = action_data.get('metadata', {})

        # Payment over threshold
        if task_type == 'payment':
            amount = metadata.get('amount', '0')
            try:
                amount_value = float(str(amount).replace('$', '').replace(',', ''))
                if amount_value > self.company_rules['payment_threshold']:
                    return True
            except:
                pass

        # Email to new contacts
        if task_type in ['email', 'email_reply']:
            # Could check if sender is in known contacts
            pass

        # Social media posts (always require approval for Silver tier)
        if task_type == 'social_post':
            return True

        return False

    def claim_task(self, filepath: Path, agent_name: str = 'default') -> Path:
        """
        Claim a task by moving it to In_Progress.

        Args:
            filepath: Path to the action file
            agent_name: Name of the agent claiming the task

        Returns:
            New path in In_Progress
        """
        # Create agent-specific subfolder
        agent_folder = self.in_progress / agent_name
        agent_folder.mkdir(parents=True, exist_ok=True)

        # Move file
        new_path = agent_folder / filepath.name
        filepath.rename(new_path)

        return new_path

    def process_task(self, filepath: Path, agent_name: str = 'default') -> Optional[Path]:
        """
        Process a single task: parse, generate plan, claim.

        Args:
            filepath: Path to the action file
            agent_name: Name of the agent

        Returns:
            Path to created plan file or None
        """
        print(f'Processing: {filepath.name}')

        # Parse action file
        action_data = self.parse_action_file(filepath)
        if not action_data:
            print(f'  Failed to parse: {filepath.name}')
            return None

        # Generate plan
        plan_filepath, plan_content = self.generate_plan(action_data)
        plan_filepath.write_text(plan_content, encoding='utf-8')
        print(f'  Plan created: {plan_filepath.name}')

        # Claim task
        claimed_path = self.claim_task(filepath, agent_name)
        print(f'  Task claimed: {claimed_path}')

        return plan_filepath


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('Plan Generator - Creates structured plans for tasks')
        print('=' * 60)
        print('Usage: python plan_generator.py <vault_path> [--process-all]')
        print('Example: python plan_generator.py ./AI_Employee_Vault')
        print('')
        print('This script reads /Needs_Action and creates Plan.md files.')
        sys.exit(1)

    vault_path = sys.argv[1]
    process_all = '--process-all' in sys.argv

    # Verify vault path exists
    if not Path(vault_path).exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    # Create generator
    generator = PlanGenerator(vault_path)

    # Check for tasks
    tasks = generator.check_needs_action()

    if not tasks:
        print('No tasks to process in /Needs_Action')
        sys.exit(0)

    print(f'Found {len(tasks)} task(s) to process')

    # Process tasks
    for filepath in tasks:
        generator.process_task(filepath)

    print(f'\nProcessing complete. {len(tasks)} plan(s) created.')


if __name__ == '__main__':
    main()
