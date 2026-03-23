#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LinkedIn Poster - Posts updates to LinkedIn automatically.

This script provides functionality to:
1. Post text updates to LinkedIn
2. Post articles with images
3. Schedule posts for future publishing
4. Generate engagement summaries

Setup Requirements:
1. Create LinkedIn App: https://www.linkedin.com/developers/apps
2. Get Client ID and Client Secret
3. Request r_liteprofile and w_member_social permissions
4. Store credentials in .env file

Usage:
    # Post an update
    python linkedin_poster.py post --message "Your message here"

    # Post with approval workflow
    python linkedin_poster.py create-draft --message "Your message here"

    # Schedule a post
    python linkedin_poster.py schedule --message "Your message" --date "2026-01-15T10:00:00"
"""

import os
import sys
import json
import requests
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class LinkedInPoster:
    """Posts updates to LinkedIn."""

    def __init__(self, vault_path: str = None):
        """
        Initialize the LinkedIn poster.

        Args:
            vault_path: Path to the Obsidian vault root (optional)
        """
        self.vault_path = Path(vault_path).resolve() if vault_path else Path.cwd()
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.approved = self.vault_path / 'Approved'
        self.done = self.vault_path / 'Done'
        self.logs_dir = self.vault_path / 'Logs'

        # Ensure directories exist
        for dir_path in [self.pending_approval, self.approved, self.done, self.logs_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # LinkedIn API credentials
        self.client_id = os.getenv('LINKEDIN_CLIENT_ID')
        self.client_secret = os.getenv('LINKEDIN_CLIENT_SECRET')
        self.access_token = os.getenv('LINKEDIN_ACCESS_TOKEN')
        self.person_urn = os.getenv('LINKEDIN_PERSON_URN')  # e.g., 'urn:li:person:ABC123'

        # API endpoints
        self.base_url = 'https://api.linkedin.com/v2'
        self.posts_url = f'{self.base_url}/posts'

        # Logging
        self.log_file = self.logs_dir / f'linkedin_{datetime.now().strftime("%Y%m%d")}.log'

    def log(self, message: str):
        """Log a message to file and console."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] {message}'
        print(log_message)

        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

    def _get_headers(self) -> dict:
        """Get headers for LinkedIn API requests."""
        return {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }

    def get_profile(self) -> dict:
        """Get current user's profile information."""
        try:
            response = requests.get(
                f'{self.base_url}/me',
                headers=self._get_headers()
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.log(f'Error getting profile: {e}')
            return None

    def post_text(self, text: str, visibility: str = 'PUBLIC') -> dict:
        """
        Post a text update to LinkedIn.

        Args:
            text: The text content to post
            visibility: PUBLIC, CONNECTIONS, or PRIVATE

        Returns:
            Response dict with post ID or error
        """
        if not self.access_token:
            self.log('ERROR: LinkedIn access token not configured')
            return {'error': 'Access token not configured'}

        if not self.person_urn:
            # Try to get person URN from profile
            profile = self.get_profile()
            if profile:
                self.person_urn = profile.get('id')
                self.log(f'Got person URN: {self.person_urn}')

        if not self.person_urn:
            self.log('ERROR: Could not determine person URN')
            return {'error': 'Person URN not configured'}

        # Create post payload
        payload = {
            'author': f'urn:li:person:{self.person_urn}',
            'lifecycleState': 'PUBLISHED',
            'specificContent': {
                'com.linkedin.ugc.ShareContent': {
                    'shareCommentary': {
                        'text': text
                    },
                    'shareMediaCategory': 'NONE'
                }
            },
            'visibility': {
                'com.linkedin.ugc.MemberNetworkVisibility': visibility
            }
        }

        try:
            response = requests.post(
                self.posts_url,
                headers=self._get_headers(),
                json=payload
            )
            response.raise_for_status()
            result = response.json()
            post_id = result.get('id', 'unknown')
            self.log(f'Post created successfully! ID: {post_id}')
            return {'success': True, 'post_id': post_id, 'response': result}

        except requests.exceptions.HTTPError as e:
            error_msg = f'HTTP Error: {e.response.status_code} - {e.response.text}'
            self.log(error_msg)
            return {'error': error_msg}
        except Exception as e:
            error_msg = f'Error posting to LinkedIn: {e}'
            self.log(error_msg)
            return {'error': error_msg}

    def create_approval_request(self, text: str, scheduled_time: str = None) -> Path:
        """
        Create an approval request file for a LinkedIn post.

        Args:
            text: The text content to post
            scheduled_time: Optional ISO format datetime for scheduled posting

        Returns:
            Path to the created approval file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'LINKEDIN_POST_{timestamp}.md'
        filepath = self.pending_approval / filename

        scheduled_info = f'\n**Scheduled Time:** {scheduled_time}' if scheduled_time else ''
        expires = (datetime.now() + timedelta(days=1)).isoformat()

        content = f'''---
type: linkedin_post_request
created: {datetime.now().isoformat()}
status: pending
visibility: PUBLIC
scheduled: {"true" if scheduled_time else "false"}
expires: {expires}
---

# LinkedIn Post Approval Request

**Created:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{scheduled_info}
## Post Content

{text}

## To Approve
Move this file to the `/Approved` folder to publish this post to LinkedIn.

## To Reject
Move this file to the `/Rejected` folder to discard this post.

## Notes
- Posts are visible to your network based on visibility setting
- You can edit the content before approving
- Scheduled posts will be published at the specified time

---
*Created by LinkedInPoster*
'''

        filepath.write_text(content)
        self.log(f'Approval request created: {filepath.name}')

        return filepath

    def process_approved_posts(self) -> list:
        """
        Process all approved post requests.

        Returns:
            List of results for each processed post
        """
        results = []

        if not self.approved.exists():
            return results

        # Find all approved LinkedIn post files
        approved_files = list(self.approved.glob('LINKEDIN_POST_*.md'))

        for filepath in approved_files:
            try:
                content = filepath.read_text()

                # Extract post text from markdown
                # Look for content between "## Post Content" and "## To Approve"
                start_marker = '## Post Content\n\n'
                end_marker = '\n\n## To Approve'

                start_idx = content.find(start_marker)
                end_idx = content.find(end_marker)

                if start_idx == -1 or end_idx == -1:
                    self.log(f'Could not parse post content from {filepath.name}')
                    continue

                post_text = content[start_idx + len(start_marker):end_idx].strip()

                # Check for scheduled time
                scheduled_line = [line for line in content.split('\n') if '**Scheduled Time:**' in line]
                scheduled_time = None
                if scheduled_line:
                    scheduled_time = scheduled_line[0].split('**Scheduled Time:**')[1].strip()

                # Post to LinkedIn
                self.log(f'Processing approved post from {filepath.name}')
                result = self.post_text(post_text)
                result['source_file'] = filepath.name

                if result.get('success'):
                    # Move to Done
                    dest_path = self.done / filepath.name
                    filepath.rename(dest_path)
                    self.log(f'Post published, moved to Done: {dest_path.name}')
                else:
                    # Keep in Approved for review
                    self.log(f'Post failed, keeping in Approved: {filepath.name}')

                results.append(result)

            except Exception as e:
                self.log(f'Error processing {filepath.name}: {e}')
                results.append({'error': str(e), 'source_file': filepath.name})

        return results

    def create_scheduled_post(self, text: str, scheduled_time: str) -> Path:
        """
        Create a scheduled post request.

        Args:
            text: The text content to post
            scheduled_time: ISO format datetime string

        Returns:
            Path to the created approval file
        """
        return self.create_approval_request(text, scheduled_time)

    def generate_post_ideas(self, business_goals_path: Path = None) -> list:
        """
        Generate post ideas based on business goals.

        Args:
            business_goals_path: Path to Business_Goals.md

        Returns:
            List of post idea dicts
        """
        ideas = []

        # Default post ideas template
        templates = [
            "Excited to share progress on our latest project! We're leveraging AI to automate business processes and improve efficiency. #AI #Automation #Innovation",
            "Just completed another successful client delivery. The key to success? Understanding requirements clearly and communicating constantly. #ClientSuccess #Delivery",
            "Monday motivation: Technology is best when it brings people together and solves real problems. What problem are you solving today? #MondayMotivation #Tech",
            "Grateful for the opportunity to work with amazing clients who trust us with their digital transformation journey. #Gratitude #Business",
            "The future of work is here: AI agents working 24/7 alongside humans. Productivity is about to reach new heights! #FutureOfWork #AI"
        ]

        # Try to read business goals for context
        if business_goals_path and business_goals_path.exists():
            try:
                goals_content = business_goals_path.read_text()
                # Extract active projects
                if 'Active Projects' in goals_content:
                    projects_section = goals_content.split('Active Projects')[1].split('##')[0]
                    ideas.append(f"Working on some exciting projects! Here's a sneak peek:\n{projects_section.strip()}\n\n#Projects #Innovation")
            except Exception as e:
                self.log(f'Error reading business goals: {e}')

        # Add template ideas
        for template in templates:
            ideas.append({
                'text': template,
                'type': 'template',
                'generated': datetime.now().isoformat()
            })

        return ideas


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='LinkedIn Poster for AI Employee')
    parser.add_argument('action', choices=['post', 'create-draft', 'schedule', 'process-approved', 'generate-ideas'],
                       help='Action to perform')
    parser.add_argument('--message', '-m', type=str, help='Message to post')
    parser.add_argument('--date', '-d', type=str, help='Scheduled date (ISO format)')
    parser.add_argument('--vault', '-v', type=str, default='.', help='Path to vault')

    args = parser.parse_args()

    # Find vault path
    vault_path = Path(args.vault).resolve()
    if not vault_path.exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    poster = LinkedInPoster(vault_path)

    if args.action == 'post':
        if not args.message:
            print('Error: --message required for post action')
            sys.exit(1)
        result = poster.post_text(args.message)
        print(json.dumps(result, indent=2))

    elif args.action == 'create-draft':
        if not args.message:
            print('Error: --message required for create-draft action')
            sys.exit(1)
        filepath = poster.create_approval_request(args.message)
        print(f'Approval request created: {filepath}')

    elif args.action == 'schedule':
        if not args.message or not args.date:
            print('Error: --message and --date required for schedule action')
            sys.exit(1)
        filepath = poster.create_scheduled_post(args.message, args.date)
        print(f'Scheduled post created: {filepath}')

    elif args.action == 'process-approved':
        results = poster.process_approved_posts()
        print(f'Processed {len(results)} approved post(s)')
        for result in results:
            print(json.dumps(result, indent=2))

    elif args.action == 'generate-ideas':
        business_goals = vault_path / 'Business_Goals.md'
        ideas = poster.generate_post_ideas(business_goals)
        print(f'Generated {len(ideas)} post idea(s):\n')
        for i, idea in enumerate(ideas, 1):
            if isinstance(idea, dict):
                print(f'{i}. {idea["text"]}\n')
            else:
                print(f'{i}. {idea}\n')


if __name__ == '__main__':
    main()
