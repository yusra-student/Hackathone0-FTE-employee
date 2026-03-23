#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Approval Workflow Processor - Handles Human-in-the-Loop (HITL) approvals.

This script:
1. Monitors the /Approved folder for approved action requests
2. Executes the approved actions using appropriate MCP servers
3. Logs results and moves files to /Done
4. Handles different action types (email, payment, social post, etc.)

Usage:
    python approval_processor.py /path/to/AI_Employee_Vault

Or run continuously with:
    python approval_processor.py /path/to/AI_Employee_Vault --interval 30
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

# Add watchers directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / 'watchers'))


class ApprovalProcessor:
    """Processes approved action requests."""

    def __init__(self, vault_path: str, check_interval: int = 30):
        """
        Initialize the approval processor.

        Args:
            vault_path: Path to the Obsidian vault root
            check_interval: Seconds between checks (default: 30)
        """
        self.vault_path = Path(vault_path).resolve()
        self.check_interval = check_interval

        # Folders
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.approved = self.vault_path / 'Approved'
        self.rejected = self.vault_path / 'Rejected'
        self.done = self.vault_path / 'Done'
        self.logs_dir = self.vault_path / 'Logs'

        # Ensure folders exist
        for folder in [self.pending_approval, self.approved, self.rejected, self.done, self.logs_dir]:
            folder.mkdir(parents=True, exist_ok=True)

        # Logging
        self.log_file = self.logs_dir / f'approval_processor_{datetime.now().strftime("%Y%m%d")}.log'

        # Track processed files
        self.processed_files = set()
        self.processed_log = self.logs_dir / 'processed_approvals.txt'
        self._load_processed_log()

    def _load_processed_log(self):
        """Load the set of already processed files."""
        if self.processed_log.exists():
            with open(self.processed_log, 'r') as f:
                self.processed_files = set(line.strip() for line in f)

    def _save_to_log(self, filename: str):
        """Save a filename to the processed log."""
        with open(self.processed_log, 'a') as f:
            f.write(filename + '\n')

    def log(self, message: str):
        """Log a message to file and console."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] {message}'
        print(log_message)

        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

    def check_approved_folder(self) -> list:
        """
        Check for new approved files.

        Returns:
            List of file paths to process
        """
        if not self.approved.exists():
            return []

        files_to_process = []
        for filepath in self.approved.glob('*.md'):
            if filepath.name not in self.processed_files:
                files_to_process.append(filepath)

        return files_to_process

    def parse_approval_file(self, filepath: Path) -> Optional[Dict[str, Any]]:
        """
        Parse an approval request file to extract action details.

        Args:
            filepath: Path to the approval file

        Returns:
            Dict with action details or None if parsing fails
        """
        try:
            content = filepath.read_text(encoding='utf-8')

            # Extract frontmatter
            if not content.startswith('---'):
                self.log(f'Invalid approval file format: {filepath.name}')
                return None

            # Find frontmatter boundaries
            end_frontmatter = content.find('---', 3)
            if end_frontmatter == -1:
                self.log(f'No closing --- found in: {filepath.name}')
                return None

            frontmatter_text = content[4:end_frontmatter].strip()
            body = content[end_frontmatter + 3:].strip()

            # Parse YAML frontmatter (simple parser, no external deps)
            metadata = {}
            for line in frontmatter_text.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()

                    # Handle boolean values
                    if value.lower() == 'true':
                        value = True
                    elif value.lower() == 'false':
                        value = False

                    metadata[key] = value

            # Extract action-specific content from body
            action_data = {
                'metadata': metadata,
                'body': body,
                'filepath': filepath,
                'filename': filepath.name
            }

            # Parse specific action types
            action_type = metadata.get('type', '')

            if action_type == 'linkedin_post_request':
                # Extract post text from between "## Post Content" and "## To Approve"
                start_marker = '## Post Content\n\n'
                end_marker = '\n\n## To Approve'

                start_idx = body.find(start_marker)
                end_idx = body.find(end_marker)

                if start_idx != -1 and end_idx != -1:
                    action_data['post_text'] = body[start_idx + len(start_marker):end_idx].strip()
                else:
                    # Fallback: use entire body
                    action_data['post_text'] = body

            elif action_type == 'email_send_request':
                # Extract email details
                action_data['email_to'] = metadata.get('to', '')
                action_data['email_subject'] = metadata.get('subject', '')
                action_data['email_body'] = body

            elif action_type == 'payment_request':
                action_data['amount'] = metadata.get('amount', '0')
                action_data['recipient'] = metadata.get('recipient', '')
                action_data['reason'] = metadata.get('reason', '')

            return action_data

        except Exception as e:
            self.log(f'Error parsing {filepath.name}: {e}')
            return None

    def execute_action(self, action_data: Dict[str, Any]) -> bool:
        """
        Execute an approved action.

        Args:
            action_data: Parsed action data

        Returns:
            True if successful, False otherwise
        """
        action_type = action_data['metadata'].get('type', '')

        self.log(f'Executing action: {action_type} from {action_data["filename"]}')

        try:
            if action_type == 'linkedin_post_request':
                return self._execute_linkedin_post(action_data)

            elif action_type == 'email_send_request':
                return self._execute_email_send(action_data)

            elif action_type == 'payment_request':
                return self._execute_payment(action_data)

            elif action_type == 'browser_action_request':
                return self._execute_browser_action(action_data)

            else:
                self.log(f'Unknown action type: {action_type}')
                return False

        except Exception as e:
            self.log(f'Error executing action: {e}')
            return False

    def _execute_linkedin_post(self, action_data: Dict[str, Any]) -> bool:
        """Execute a LinkedIn post action."""
        post_text = action_data.get('post_text', '')

        if not post_text:
            self.log('No post text found')
            return False

        # Call LinkedIn poster script
        vault_path = str(self.vault_path)
        linkedin_script = Path(__file__).parent / 'watchers' / 'linkedin_poster.py'

        if not linkedin_script.exists():
            self.log('LinkedIn poster script not found')
            return False

        try:
            result = subprocess.run(
                [sys.executable, str(linkedin_script), 'post', '--message', post_text, '--vault', vault_path],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode == 0:
                self.log(f'LinkedIn post successful: {result.stdout}')
                return True
            else:
                self.log(f'LinkedIn post failed: {result.stderr}')
                return False

        except subprocess.TimeoutExpired:
            self.log('LinkedIn post timed out')
            return False
        except Exception as e:
            self.log(f'Error posting to LinkedIn: {e}')
            return False

    def _execute_email_send(self, action_data: Dict[str, Any]) -> bool:
        """Execute an email send action."""
        # This would integrate with an email MCP server
        # For now, log the action and return True for demo purposes
        self.log(f'Email send action (demo mode):')
        self.log(f'  To: {action_data.get("email_to", "N/A")}')
        self.log(f'  Subject: {action_data.get("email_subject", "N/A")}')

        # TODO: Integrate with actual email MCP server
        # For Silver tier, this is a placeholder for actual implementation

        return True  # Demo success

    def _execute_payment(self, action_data: Dict[str, Any]) -> bool:
        """Execute a payment action."""
        # This would integrate with a payment MCP server
        # For now, log the action and return True for demo purposes
        self.log(f'Payment action (demo mode):')
        self.log(f'  Amount: {action_data.get("amount", "N/A")}')
        self.log(f'  Recipient: {action_data.get("recipient", "N/A")}')
        self.log(f'  Reason: {action_data.get("reason", "N/A")}')

        # TODO: Integrate with actual payment MCP server
        # For Silver tier, this is a placeholder for actual implementation

        return True  # Demo success

    def _execute_browser_action(self, action_data: Dict[str, Any]) -> bool:
        """Execute a browser automation action using Playwright MCP."""
        # This would use the Playwright MCP server
        self.log(f'Browser action (demo mode):')
        self.log(f'  Action: {action_data.get("metadata", {}).get("action", "N/A")}')

        # TODO: Integrate with Playwright MCP server
        # See .qwen/skills/browsing-with-playwright/scripts/mcp-client.py

        return True  # Demo success

    def process_file(self, filepath: Path) -> bool:
        """
        Process a single approved file.

        Args:
            filepath: Path to the approved file

        Returns:
            True if successfully processed
        """
        self.log(f'Processing: {filepath.name}')

        # Parse the file
        action_data = self.parse_approval_file(filepath)
        if not action_data:
            self.log(f'Failed to parse: {filepath.name}')
            return False

        # Execute the action
        success = self.execute_action(action_data)

        if success:
            # Move to Done
            dest_path = self.done / filepath.name
            filepath.rename(dest_path)
            self.log(f'Moved to Done: {dest_path.name}')

            # Log the action
            self._log_action(action_data, 'success')
        else:
            # Keep in Approved for manual review
            self.log(f'Action failed, keeping in Approved: {filepath.name}')
            self._log_action(action_data, 'failed')

        # Mark as processed
        self._save_to_log(filepath.name)

        return success

    def _log_action(self, action_data: Dict[str, Any], result: str):
        """Log action to JSON audit log."""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'action_type': action_data['metadata'].get('type', 'unknown'),
            'source_file': action_data['filename'],
            'result': result,
            'metadata': action_data['metadata']
        }

        # Append to daily log
        log_file = self.logs_dir / f'actions_{datetime.now().strftime("%Y%m%d")}.json'

        if log_file.exists():
            try:
                with open(log_file, 'r') as f:
                    logs = json.load(f)
            except:
                logs = []
        else:
            logs = []

        logs.append(log_entry)

        with open(log_file, 'w') as f:
            json.dump(logs, f, indent=2)

    def run(self):
        """Main run loop."""
        self.log('=' * 60)
        self.log('Approval Processor Starting...')
        self.log(f'Vault path: {self.vault_path}')
        self.log(f'Check interval: {self.check_interval}s')
        self.log('=' * 60)

        try:
            while True:
                try:
                    files = self.check_approved_folder()
                    if files:
                        self.log(f'Found {len(files)} approved file(s)')
                        for filepath in files:
                            self.process_file(filepath)
                    else:
                        self.log.debug('No approved files to process')
                except Exception as e:
                    self.log(f'Error in processing loop: {e}', exc_info=True)

                import time
                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            self.log('Approval Processor stopped by user')
        except Exception as e:
            self.log(f'Fatal error: {e}', exc_info=True)
            raise


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('Approval Processor - Human-in-the-Loop workflow')
        print('=' * 60)
        print('Usage: python approval_processor.py <vault_path> [--interval <seconds>]')
        print('Example: python approval_processor.py ./AI_Employee_Vault --interval 30')
        print('')
        print('This script monitors the /Approved folder and executes approved actions.')
        print('Move approval requests from /Pending_Approval to /Approved to trigger execution.')
        sys.exit(1)

    vault_path = sys.argv[1]
    interval = 30  # Default

    # Parse optional interval argument
    if '--interval' in sys.argv:
        try:
            idx = sys.argv.index('--interval')
            interval = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            pass

    # Verify vault path exists
    if not Path(vault_path).exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    # Create and run processor
    processor = ApprovalProcessor(vault_path, interval)
    processor.run()


if __name__ == '__main__':
    main()
