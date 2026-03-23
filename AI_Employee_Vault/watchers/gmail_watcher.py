#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gmail Watcher - Monitors Gmail for new important/unread messages.

When new emails arrive, this watcher:
1. Connects to Gmail API
2. Checks for unread/important messages
3. Creates action files in Needs_Action folder with email content

Setup Requirements:
1. Enable Gmail API: https://developers.google.com/gmail/api/quickstart/python
2. Download credentials.json to watchers/credentials/
3. First run will open browser for OAuth authorization
4. Token will be saved to watchers/credentials/token.json

Usage:
    python gmail_watcher.py /path/to/AI_Employee_Vault

Or run continuously with:
    python gmail_watcher.py /path/to/AI_Employee_Vault --interval 120
"""

import os
import sys
import base64
from pathlib import Path
from datetime import datetime
from email import message_from_bytes

# Try to import Google libraries
try:
    from google.oauth2.credentials import Credentials
    from google.oauth2 import client_config
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
    from google.auth.exceptions import RefreshError
    GOOGLE_LIBS_AVAILABLE = True
except ImportError:
    GOOGLE_LIBS_AVAILABLE = False

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher


# Gmail API scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


class GmailWatcher(BaseWatcher):
    """Watches Gmail for new important/unread messages."""

    def __init__(self, vault_path: str, check_interval: int = 120, credentials_dir: str = None):
        """
        Initialize the Gmail watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            check_interval: Seconds between checks (default: 120)
            credentials_dir: Path to credentials folder (default: watchers/credentials)
        """
        # Convert to absolute path
        vault_path = str(Path(vault_path).resolve())

        super().__init__(vault_path, check_interval)

        # Set credentials directory
        if credentials_dir:
            self.credentials_dir = Path(credentials_dir)
        else:
            self.credentials_dir = Path(__file__).parent / 'credentials'

        self.credentials_dir.mkdir(parents=True, exist_ok=True)

        self.token_file = self.credentials_dir / 'token.json'
        self.credentials_file = self.credentials_dir / 'credentials.json'

        # Track processed message IDs to avoid duplicates
        self.processed_ids = set()
        self.processed_log = self.vault_path / 'Logs' / 'processed_emails.txt'

        # Load processed emails log
        self._load_processed_log()

        # Initialize Gmail service
        self.service = None
        if GOOGLE_LIBS_AVAILABLE:
            self._authenticate()
        else:
            self.logger.warning('Google API libraries not installed. Run: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')

    def _load_processed_log(self):
        """Load the set of already processed message IDs."""
        if self.processed_log.exists():
            with open(self.processed_log, 'r') as f:
                self.processed_ids = set(line.strip() for line in f)

    def _save_to_log(self, message_id: str):
        """Save a message ID to the processed log."""
        with open(self.processed_log, 'a') as f:
            f.write(message_id + '\n')

    def _authenticate(self):
        """Authenticate with Gmail API."""
        creds = None

        # Load existing token
        if self.token_file.exists():
            try:
                creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
            except Exception as e:
                self.logger.error(f'Error loading token: {e}')
                creds = None

        # Refresh or get new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except RefreshError:
                    self.logger.error('Token refresh failed. Please re-authenticate.')
                    self.token_file.unlink(missing_ok=True)
                    return

            if not creds or not creds.valid:
                # Need to authenticate via browser
                if self.credentials_file.exists():
                    self.logger.info('Opening browser for Gmail authentication...')
                    try:
                        flow = InstalledAppFlow.from_client_secrets_file(
                            self.credentials_file, SCOPES)
                        creds = flow.run_local_server(port=0)

                        # Save credentials
                        with open(self.token_file, 'w') as f:
                            f.write(creds.to_json())
                        self.logger.info('Authentication successful!')
                    except Exception as e:
                        self.logger.error(f'Authentication failed: {e}')
                        return
                else:
                    self.logger.error(
                        f'credentials.json not found at {self.credentials_file}\n'
                        'Please download from: https://developers.google.com/gmail/api/quickstart/python'
                    )
                    return

        # Build Gmail service
        try:
            self.service = build('gmail', 'v1', credentials=creds)
            self.logger.info('Gmail service initialized')
        except Exception as e:
            self.logger.error(f'Error building Gmail service: {e}')
            self.service = None

    def check_for_updates(self) -> list:
        """
        Check for new unread/important emails.

        Returns:
            List of message dicts that need processing
        """
        if not self.service:
            return []

        try:
            # Search for unread messages (optionally filter by important)
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=10
            ).execute()

            messages = results.get('messages', [])
            new_messages = []

            for msg in messages:
                if msg['id'] not in self.processed_ids:
                    new_messages.append(msg)

            return new_messages

        except Exception as e:
            self.logger.error(f'Error checking Gmail: {e}')

            # Try to re-authenticate on error
            if 'unauthorized' in str(e).lower() or 'token' in str(e).lower():
                self._authenticate()

            return []

    def _get_message_details(self, message_id: str) -> dict:
        """Get full message details."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()

            # Extract headers
            headers = message.get('payload', {}).get('headers', [])
            header_dict = {}
            for h in headers:
                header_dict[h['name']] = h['value']

            # Get body
            body = self._extract_body(message)

            # Get attachments info
            attachments = self._get_attachments_info(message)

            return {
                'id': message_id,
                'snippet': message.get('snippet', ''),
                'from': header_dict.get('From', 'Unknown'),
                'to': header_dict.get('To', ''),
                'subject': header_dict.get('Subject', 'No Subject'),
                'date': header_dict.get('Date', ''),
                'body': body,
                'attachments': attachments,
                'thread_id': message.get('threadId', '')
            }

        except Exception as e:
            self.logger.error(f'Error getting message details: {e}')
            return None

    def _extract_body(self, message: dict) -> str:
        """Extract the plain text body from a message."""
        try:
            parts = message.get('payload', {}).get('parts', [])

            # Try to find plain text part
            for part in parts:
                if part.get('mimeType') == 'text/plain':
                    data = part.get('body', {}).get('data')
                    if data:
                        return base64.urlsafe_b64decode(data).decode('utf-8')

            # Try HTML if no plain text
            for part in parts:
                if part.get('mimeType') == 'text/html':
                    data = part.get('body', {}).get('data')
                    if data:
                        html = base64.urlsafe_b64decode(data).decode('utf-8')
                        # Simple HTML to text conversion
                        import re
                        text = re.sub('<[^<]+?>', '', html)
                        return text

            # Fallback to snippet
            return message.get('snippet', '')

        except Exception as e:
            self.logger.error(f'Error extracting body: {e}')
            return message.get('snippet', '')

    def _get_attachments_info(self, message: dict) -> list:
        """Get information about attachments."""
        attachments = []
        try:
            parts = message.get('payload', {}).get('parts', [])
            for part in parts:
                if part.get('body', {}).get('attachmentId'):
                    attachments.append({
                        'filename': part.get('filename', 'attachment'),
                        'attachment_id': part['body']['attachmentId'],
                        'size': part.get('body', {}).get('size', 0)
                    })
        except Exception as e:
            self.logger.error(f'Error getting attachments: {e}')
        return attachments

    def create_action_file(self, message: dict) -> Path:
        """
        Create an action file for the email.

        Args:
            message: Message dict with id and other details

        Returns:
            Path to the created file
        """
        # Get full message details
        msg_details = self._get_message_details(message['id'])
        if not msg_details:
            self.logger.error(f'Failed to get details for message {message["id"]}')
            return None

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_id = f"{msg_details['id']}"

        # Sanitize subject for filename
        safe_subject = "".join(c if c.isalnum() or c in ' -_' else '_' for c in msg_details['subject'][:30])

        # Create metadata file
        metadata_path = self.needs_action / f'EMAIL_{timestamp}_{safe_subject}.md'

        # Determine priority based on sender/subject
        priority = self._determine_priority(msg_details)

        content = f'''---
type: email
from: {msg_details['from']}
to: {msg_details['to']}
subject: {msg_details['subject']}
received: {datetime.now().isoformat()}
priority: {priority}
status: pending
message_id: {msg_details['id']}
thread_id: {msg_details['thread_id']}
---

# Email Received

**From:** {msg_details['from']}

**To:** {msg_details['to']}

**Subject:** {msg_details['subject']}

**Received:** {msg_details['date']}

## Email Content

{msg_details['body']}

## Attachments
{self._format_attachments(msg_details['attachments'])}

## Suggested Actions

- [ ] Read and understand email
- [ ] Draft reply if needed
- [ ] Take required action
- [ ] Move to /Done when complete

## Reply Draft

<!-- Write your reply draft here. AI can help draft based on Company_Handbook rules -->

---
*Created by GmailWatcher*
'''

        metadata_path.write_text(content)

        # Log as processed
        self._save_to_log(message['id'])

        return metadata_path

    def _determine_priority(self, msg_details: dict) -> str:
        """Determine email priority based on content."""
        subject = msg_details['subject'].lower()
        body = msg_details['body'].lower()
        from_email = msg_details['from'].lower()

        # High priority keywords
        high_priority_keywords = ['urgent', 'asap', 'emergency', 'help', 'invoice', 'payment', 'deadline']

        # Check for high priority
        for keyword in high_priority_keywords:
            if keyword in subject or keyword in body:
                return 'high'

        # Check if from important contact (you can customize this)
        # For now, just return medium
        return 'medium'

    def _format_attachments(self, attachments: list) -> str:
        """Format attachments as Markdown."""
        if not attachments:
            return 'No attachments'

        lines = ['| Filename | Size |', '|----------|------|']
        for att in attachments:
            size = self._format_size(att.get('size', 0))
            lines.append(f"| {att['filename']} | {size} |")

        return '\n'.join(lines)

    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f'{size_bytes:.2f} {unit}'
            size_bytes /= 1024.0
        return f'{size_bytes:.2f} TB'

    def run(self):
        """Main run loop with re-authentication support."""
        self.logger.info(f'Starting {self.__class__.__name__}')
        self.logger.info(f'Vault path: {self.vault_path}')
        self.logger.info(f'Check interval: {self.check_interval}s')

        if not GOOGLE_LIBS_AVAILABLE:
            self.logger.error('Google API libraries not available. Install with: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
            return

        if not self.service:
            self.logger.error('Gmail service not initialized. Check credentials.')
            return

        try:
            while True:
                try:
                    items = self.check_for_updates()
                    if items:
                        self.logger.info(f'Found {len(items)} new email(s)')
                        for item in items:
                            filepath = self.create_action_file(item)
                            if filepath:
                                self.logger.info(f'Created action file: {filepath.name}')
                    else:
                        self.logger.debug('No new emails')

                    # Re-authenticate periodically (every 10 checks)
                    if not hasattr(self, '_check_count'):
                        self._check_count = 0
                    self._check_count += 1
                    if self._check_count % 10 == 0:
                        self._authenticate()

                except Exception as e:
                    self.logger.error(f'Error processing emails: {e}', exc_info=True)

                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            self.logger.info(f'{self.__class__.__name__} stopped by user')
        except Exception as e:
            self.logger.error(f'Fatal error: {e}', exc_info=True)
            raise


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('Usage: python gmail_watcher.py <vault_path> [--interval <seconds>]')
        print('Example: python gmail_watcher.py ./AI_Employee_Vault --interval 120')
        print('')
        print('Setup:')
        print('1. Download credentials.json from Google Cloud Console')
        print('2. Place in watchers/credentials/ folder')
        print('3. First run will open browser for OAuth authorization')
        sys.exit(1)

    vault_path = sys.argv[1]
    interval = 120  # Default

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
    watcher = GmailWatcher(vault_path, interval)
    watcher.run()


if __name__ == '__main__':
    main()
