#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Orchestrator - Master control script for AI Employee.

This script:
1. Starts all watcher processes
2. Monitors their health
3. Triggers Qwen Code processing when files are detected
4. Provides a single command to run the entire system

Usage:
    python orchestrator.py /path/to/AI_Employee_Vault

Or with auto-processing:
    python orchestrator.py /path/to/AI_Employee_Vault --auto
"""

import os
import sys
import time
import signal
import subprocess
from pathlib import Path
from datetime import datetime


class Orchestrator:
    """Main orchestrator for AI Employee system."""

    def __init__(self, vault_path: str, auto_process: bool = False):
        """
        Initialize the orchestrator.

        Args:
            vault_path: Path to the Obsidian vault
            auto_process: If True, automatically trigger Qwen Code when files detected
        """
        self.vault_path = Path(vault_path).resolve()
        self.auto_process = auto_process
        self.watchers_dir = self.vault_path / 'watchers'
        self.needs_action = self.vault_path / 'Needs_Action'
        self.logs_dir = self.vault_path / 'Logs'

        # Ensure directories exist
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        # Process tracking
        self.watcher_process = None
        self.running = True

        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # Logging
        self.log_file = self.logs_dir / f'orchestrator_{datetime.now().strftime("%Y%m%d")}.log'

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.log(f'Received signal {signum}, shutting down...')
        self.running = False

    def log(self, message: str):
        """Log a message to file and console."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] {message}'
        print(log_message)

        # Append to log file
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

    def start_watcher(self):
        """Start the file system watcher."""
        self.log('Starting File System Watcher...')

        try:
            self.watcher_process = subprocess.Popen(
                [
                    sys.executable,
                    str(self.watchers_dir / 'filesystem_watcher.py'),
                    str(self.vault_path),
                    '--interval', '30'
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            self.log(f'Watcher started with PID {self.watcher_process.pid}')
            return True
        except Exception as e:
            self.log(f'Failed to start watcher: {e}')
            return False

    def stop_watcher(self):
        """Stop the file system watcher."""
        if self.watcher_process:
            self.log('Stopping File System Watcher...')
            self.watcher_process.terminate()
            try:
                self.watcher_process.wait(timeout=5)
                self.log('Watcher stopped')
            except subprocess.TimeoutExpired:
                self.log('Force killing watcher...')
                self.watcher_process.kill()

    def check_needs_action(self) -> int:
        """Check number of files in Needs_Action folder."""
        if not self.needs_action.exists():
            return 0

        count = len(list(self.needs_action.glob('*.md')))
        return count

    def trigger_qwen_processing(self):
        """Trigger Qwen Code to process pending items."""
        self.log('Triggering Qwen Code processing...')

        # Create a processing prompt file
        prompt_file = self.vault_path / 'Plans' / 'auto_process_prompt.md'
        prompt_file.parent.mkdir(parents=True, exist_ok=True)

        content = f'''---
type: auto_process_request
created: {datetime.now().isoformat()}
status: pending
---

# Automatic Processing Request

**Triggered by:** Orchestrator
**Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Instructions for Qwen Code

1. Check /Needs_Action folder for pending items
2. For each item:
   - Read and understand the content
   - Create a plan in /Plans/
   - Execute the plan (or create approval request if needed)
   - Move processed files to /Done/
3. Update Dashboard.md with activity summary

## Note

This is an automated processing request from the Orchestrator.
'''

        prompt_file.write_text(content)
        self.log(f'Processing prompt created: {prompt_file.name}')

        # In auto mode, you could call Qwen Code here
        # For now, we just create the prompt file
        self.log('Qwen Code processing triggered (manual execution required)')

    def show_status(self):
        """Display current system status."""
        print('\n' + '=' * 60)
        print('AI Employee System Status')
        print('=' * 60)

        # Watcher status
        if self.watcher_process and self.watcher_process.poll() is None:
            watcher_status = '✓ Running'
        else:
            watcher_status = '✗ Stopped'

        print(f'File System Watcher: {watcher_status}')

        # Folder counts
        inbox_count = len(list((self.vault_path / 'Inbox').glob('*'))) if (self.vault_path / 'Inbox').exists() else 0
        needs_action_count = self.check_needs_action()
        pending_approval = len(list((self.vault_path / 'Pending_Approval').glob('*.md'))) if (self.vault_path / 'Pending_Approval').exists() else 0
        done_count = len(list((self.vault_path / 'Done').glob('*'))) if (self.vault_path / 'Done').exists() else 0

        print(f'\nFolder Status:')
        print(f'  Inbox:            {inbox_count} files')
        print(f'  Needs_Action:     {needs_action_count} files')
        print(f'  Pending_Approval: {pending_approval} files')
        print(f'  Done:             {done_count} files')

        print('\n' + '=' * 60)

    def run(self):
        """Main orchestrator run loop."""
        self.log('=' * 60)
        self.log('AI Employee Orchestrator Starting...')
        self.log(f'Vault Path: {self.vault_path}')
        self.log(f'Auto-Process: {self.auto_process}')
        self.log('=' * 60)

        # Start watcher
        if not self.start_watcher():
            self.log('Failed to start watcher. Exiting.')
            return 1

        # Show initial status
        self.show_status()

        last_check = 0
        check_interval = 60  # Check every 60 seconds

        try:
            while self.running:
                # Check watcher health
                if self.watcher_process and self.watcher_process.poll() is not None:
                    self.log('Watcher crashed! Restarting...')
                    self.start_watcher()

                # Auto-process if enabled
                if self.auto_process:
                    current_time = time.time()
                    if current_time - last_check >= check_interval:
                        needs_action_count = self.check_needs_action()
                        if needs_action_count > 0:
                            self.log(f'Detected {needs_action_count} pending item(s)')
                            self.trigger_qwen_processing()
                        last_check = current_time

                time.sleep(5)

        except Exception as e:
            self.log(f'Error in orchestrator: {e}')
            return 1
        finally:
            self.stop_watcher()
            self.log('Orchestrator stopped')

        return 0


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('AI Employee Orchestrator')
        print('=' * 60)
        print('Usage:')
        print('  python orchestrator.py <vault_path> [--auto]')
        print('')
        print('Options:')
        print('  --auto    Automatically trigger Qwen Code when files detected')
        print('')
        print('Example:')
        print('  python orchestrator.py ./AI_Employee_Vault --auto')
        sys.exit(1)

    vault_path = sys.argv[1]
    auto_process = '--auto' in sys.argv

    # Verify vault path exists
    if not Path(vault_path).exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    # Create and run orchestrator
    orchestrator = Orchestrator(vault_path, auto_process)
    exit_code = orchestrator.run()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
