#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WhatsApp Watcher - Monitors WhatsApp Web for new messages with urgent keywords.

This watcher uses Playwright to automate WhatsApp Web and detect messages
containing keywords like "urgent", "asap", "invoice", "payment", "help".

When matching messages are found, it creates action files in Needs_Action folder.

Setup Requirements:
1. Install Playwright: pip install playwright
2. Install browsers: playwright install
3. First run will require QR code scan to authenticate WhatsApp Web
4. Session will be saved to watchers/whatsapp_session/

WARNING: Be aware of WhatsApp's terms of service when using automation.
This is for personal use only.

Usage:
    python whatsapp_watcher.py /path/to/AI_Employee_Vault

Or run continuously with:
    python whatsapp_watcher.py /path/to/AI_Employee_Vault --interval 60
"""

import os
import sys
import time
import json
from pathlib import Path
from datetime import datetime

# Try to import Playwright
try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher


class WhatsAppWatcher(BaseWatcher):
    """Watches WhatsApp Web for new messages with urgent keywords."""

    def __init__(self, vault_path: str, check_interval: int = 60, session_dir: str = None):
        """
        Initialize the WhatsApp watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            check_interval: Seconds between checks (default: 60)
            session_dir: Path to session storage folder (default: watchers/whatsapp_session)
        """
        # Convert to absolute path
        vault_path = str(Path(vault_path).resolve())

        super().__init__(vault_path, check_interval)

        # Set session directory
        if session_dir:
            self.session_dir = Path(session_dir)
        else:
            self.session_dir = Path(__file__).parent / 'whatsapp_session'

        self.session_dir.mkdir(parents=True, exist_ok=True)

        # Keywords to watch for (case-insensitive)
        self.keywords = ['urgent', 'asap', 'emergency', 'invoice', 'payment', 'help', 'important', 'deadline']

        # Track processed messages to avoid duplicates
        self.processed_messages = set()
        self.processed_log = self.vault_path / 'Logs' / 'processed_whatsapp.txt'

        # Load processed messages log
        self._load_processed_log()

        if not PLAYWRIGHT_AVAILABLE:
            self.logger.error('Playwright not installed. Install with: pip install playwright')
            self.logger.info('Then run: playwright install')

    def _load_processed_log(self):
        """Load the set of already processed messages."""
        if self.processed_log.exists():
            with open(self.processed_log, 'r') as f:
                self.processed_messages = set(line.strip() for line in f)

    def _save_to_log(self, message_id: str):
        """Save a message ID to the processed log."""
        with open(self.processed_log, 'a') as f:
            f.write(message_id + '\n')

    def check_for_updates(self) -> list:
        """
        Check for new WhatsApp messages with urgent keywords.

        Returns:
            List of message dicts that need processing
        """
        if not PLAYWRIGHT_AVAILABLE:
            return []

        messages = []

        try:
            with sync_playwright() as p:
                # Launch browser with persistent context (saves session)
                browser = p.chromium.launch_persistent_context(
                    str(self.session_dir),
                    headless=True,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--no-sandbox'
                    ]
                )

                page = browser.pages[0] if browser.pages else browser.new_page()

                # Navigate to WhatsApp Web
                self.logger.info('Navigating to WhatsApp Web...')
                page.goto('https://web.whatsapp.com', timeout=60000)

                try:
                    # Wait for chat list to load (indicates successful login)
                    page.wait_for_selector('[data-testid="chat-list"]', timeout=30000)
                    self.logger.info('WhatsApp Web loaded successfully')

                    # Small delay for content to load
                    time.sleep(3)

                    # Find all chat items with unread messages
                    # WhatsApp Web structure may change, these selectors are current as of 2026
                    unread_chats = page.query_selector_all('[aria-label*="unread"]')

                    self.logger.info(f'Found {len(unread_chats)} unread chat(s)')

                    for chat in unread_chats:
                        try:
                            # Extract chat information
                            chat_element = chat.query_selector('[dir="auto"]')
                            if chat_element:
                                chat_name = chat_element.inner_text()
                            else:
                                chat_name = 'Unknown Contact'

                            # Get message preview text
                            message_element = chat.query_selector('span[title*="..."]')
                            if not message_element:
                                message_element = chat.query_selector('[data-testid="chat-cell-message"]')

                            if message_element:
                                message_text = message_element.inner_text().lower()

                                # Check if message contains urgent keywords
                                matching_keywords = [kw for kw in self.keywords if kw in message_text]

                                if matching_keywords:
                                    # Create unique message ID
                                    message_id = f"{chat_name}_{int(time.time())}"

                                    if message_id not in self.processed_messages:
                                        messages.append({
                                            'id': message_id,
                                            'chat_name': chat_name,
                                            'message_text': message_text,
                                            'keywords_found': matching_keywords,
                                            'timestamp': datetime.now().isoformat()
                                        })
                                        self.logger.info(
                                            f"Urgent message from {chat_name}: {message_text[:50]}..."
                                        )

                        except Exception as e:
                            self.logger.debug(f'Error processing chat: {e}')
                            continue

                except PlaywrightTimeout:
                    self.logger.warning('Timeout waiting for WhatsApp Web to load')
                    self.logger.info('Please ensure WhatsApp Web session is authenticated')

                finally:
                    browser.close()

        except Exception as e:
            self.logger.error(f'Error checking WhatsApp: {e}')

        return messages

    def create_action_file(self, message: dict) -> Path:
        """
        Create an action file for the WhatsApp message.

        Args:
            message: Message dict with chat_name, message_text, etc.

        Returns:
            Path to the created file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_chat_name = "".join(c if c.isalnum() or c in ' -_' else '_' for c in message['chat_name'][:20])

        # Create metadata file
        metadata_path = self.needs_action / f'WHATSAPP_{timestamp}_{safe_chat_name}.md'

        # Determine priority based on keywords
        priority = 'high' if 'urgent' in message['keywords_found'] or 'emergency' in message['keywords_found'] else 'medium'

        content = f'''---
type: whatsapp_message
from: {message['chat_name']}
received: {message['timestamp']}
priority: {priority}
status: pending
keywords: {', '.join(message['keywords_found'])}
message_id: {message['id']}
---

# WhatsApp Message Received

**From:** {message['chat_name']}

**Received:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

**Priority:** {priority}

**Keywords Detected:** {', '.join(message['keywords_found'])}

## Message Content

{message['message_text']}

## Suggested Actions

- [ ] Review message content
- [ ] Determine if immediate response needed
- [ ] Draft reply if needed
- [ ] Take required action
- [ ] Move to /Done when complete

## Reply Draft

<!-- Write your reply draft here. AI can help draft based on Company_Handbook rules -->

---
*Created by WhatsAppWatcher*
'''

        metadata_path.write_text(content)

        # Log as processed
        self._save_to_log(message['id'])

        return metadata_path

    def run(self):
        """Main run loop."""
        self.logger.info(f'Starting {self.__class__.__name__}')
        self.logger.info(f'Vault path: {self.vault_path}')
        self.logger.info(f'Check interval: {self.check_interval}s')
        self.logger.info(f'Keywords: {self.keywords}')

        if not PLAYWRIGHT_AVAILABLE:
            self.logger.error('Playwright not available. Install with: pip install playwright && playwright install')
            return

        try:
            while True:
                try:
                    items = self.check_for_updates()
                    if items:
                        self.logger.info(f'Found {len(items)} urgent message(s)')
                        for item in items:
                            filepath = self.create_action_file(item)
                            self.logger.info(f'Created action file: {filepath.name}')
                    else:
                        self.logger.debug('No urgent messages')
                except Exception as e:
                    self.logger.error(f'Error processing messages: {e}', exc_info=True)

                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            self.logger.info(f'{self.__class__.__name__} stopped by user')
        except Exception as e:
            self.logger.error(f'Fatal error: {e}', exc_info=True)
            raise


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('WhatsApp Watcher - Monitors WhatsApp Web for urgent messages')
        print('=' * 60)
        print('Usage: python whatsapp_watcher.py <vault_path> [--interval <seconds>]')
        print('Example: python whatsapp_watcher.py ./AI_Employee_Vault --interval 60')
        print('')
        print('Setup:')
        print('1. Install Playwright: pip install playwright')
        print('2. Install browsers: playwright install')
        print('3. First run will require QR code scan to authenticate')
        print('4. Session will be saved for future runs')
        print('')
        print('WARNING: Be aware of WhatsApp\'s terms of service.')
        print('This is for personal use only.')
        sys.exit(1)

    vault_path = sys.argv[1]
    interval = 60  # Default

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

    # Create and run watcher
    watcher = WhatsAppWatcher(vault_path, interval)
    watcher.run()


if __name__ == '__main__':
    main()
