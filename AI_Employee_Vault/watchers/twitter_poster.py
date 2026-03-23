#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Twitter/X Poster - Gold Tier Feature

Posts updates to Twitter/X with approval workflow.

Setup Requirements:
1. Create Twitter Developer App at https://developer.twitter.com/
2. Get API Key, API Secret, Access Token, Access Token Secret
3. Store in .env file

Usage:
    python twitter_poster.py create-draft -m "Your message here"
    python twitter_poster.py post -m "Your message here"  # Direct post
    python twitter_poster.py process-approved
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List
from dotenv import load_dotenv

# Try to import tweepy
try:
    import tweepy
    TWEETY_AVAILABLE = True
except ImportError:
    TWEETY_AVAILABLE = False

load_dotenv()


class TwitterPoster:
    """Posts updates to Twitter/X."""

    def __init__(self, vault_path: str):
        """
        Initialize the Twitter poster.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path).resolve()
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.approved = self.vault_path / 'Approved'
        self.done = self.vault_path / 'Done'
        self.logs_dir = self.vault_path / 'Logs'

        # Ensure directories exist
        for directory in [self.pending_approval, self.approved, self.done, self.logs_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Twitter API credentials
        self.api_key = os.getenv('TWITTER_API_KEY')
        self.api_secret = os.getenv('TWITTER_API_SECRET')
        self.access_token = os.getenv('TWITTER_ACCESS_TOKEN')
        self.access_token_secret = os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
        self.bearer_token = os.getenv('TWITTER_BEARER_TOKEN')

        # Initialize client
        self.client = None
        self._initialize_client()

        # Logging
        self.log_file = self.logs_dir / f'twitter_{datetime.now().strftime("%Y%m%d")}.log'

    def _initialize_client(self):
        """Initialize Twitter API client."""
        if not TWEETY_AVAILABLE:
            print('Tweepy not installed. Install with: pip install tweepy')
            return

        if all([self.api_key, self.api_secret, self.access_token, self.access_token_secret]):
            try:
                self.client = tweepy.Client(
                    consumer_key=self.api_key,
                    consumer_secret=self.api_secret,
                    access_token=self.access_token,
                    access_token_secret=self.access_token_secret,
                    wait_on_rate_limit=True
                )
                print('Twitter client initialized')
            except Exception as e:
                print(f'Error initializing Twitter client: {e}')
        else:
            print('Twitter credentials not configured. Set TWITTER_* environment variables.')

    def log(self, message: str):
        """Log a message."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] {message}'
        print(log_message)

        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

    def post_tweet(self, text: str, media_paths: Optional[List[str]] = None) -> Dict:
        """
        Post a tweet.

        Args:
            text: Tweet text (max 280 characters)
            media_paths: Optional list of media file paths

        Returns:
            Result dict with success status and tweet ID
        """
        if not self.client:
            return {'error': 'Twitter client not initialized'}

        if len(text) > 280:
            return {'error': 'Tweet text exceeds 280 character limit'}

        try:
            # Post tweet
            response = self.client.create_tweet(text=text)
            tweet_id = response.data['id']

            self.log(f'Tweet posted successfully! ID: {tweet_id}')

            return {
                'success': True,
                'tweet_id': tweet_id,
                'text': text,
                'posted_at': datetime.now().isoformat()
            }

        except Exception as e:
            error_msg = f'Error posting tweet: {str(e)}'
            self.log(error_msg)
            return {'error': error_msg}

    def create_approval_request(self, text: str, scheduled_time: Optional[str] = None) -> Path:
        """
        Create an approval request for a tweet.

        Args:
            text: Tweet text
            scheduled_time: Optional scheduled time

        Returns:
            Path to approval request file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'TWITTER_POST_{timestamp}.md'
        filepath = self.pending_approval / filename

        scheduled_info = f'\n**Scheduled Time:** {scheduled_time}' if scheduled_time else ''

        content = f'''---
type: twitter_post_request
created: {datetime.now().isoformat()}
status: pending
scheduled: {"true" if scheduled_time else "false"}
expires: {(datetime.now() + timedelta(days=1)).isoformat()}
---

# Twitter Post Approval Request

**Created:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{scheduled_info}
## Tweet Content

{text}

**Character Count:** {len(text)}/280

## To Approve
Move this file to the `/Approved` folder to publish this tweet.

## To Reject
Move this file to the `/Rejected` folder to discard this tweet.

## Notes
- Tweets are limited to 280 characters
- Public visibility
- Can include images/videos (up to 4)

---
*Created by TwitterPoster*
'''

        filepath.write_text(content, encoding='utf-8')
        self.log(f'Approval request created: {filepath.name}')

        return filepath

    def process_approved_posts(self) -> List[Dict]:
        """Process all approved tweet requests."""
        results = []

        if not self.approved.exists():
            return results

        approved_files = list(self.approved.glob('TWITTER_POST_*.md'))

        for filepath in approved_files:
            try:
                content = filepath.read_text(encoding='utf-8')

                # Extract tweet text
                start_marker = '## Tweet Content\n\n'
                end_marker = '\n\n**Character Count:**'

                start_idx = content.find(start_marker)
                end_idx = content.find(end_marker)

                if start_idx == -1 or end_idx == -1:
                    self.log(f'Could not parse tweet from {filepath.name}')
                    continue

                tweet_text = content[start_idx + len(start_marker):end_idx].strip()

                # Post to Twitter
                self.log(f'Processing approved tweet from {filepath.name}')
                result = self.post_tweet(tweet_text)
                result['source_file'] = filepath.name

                if result.get('success'):
                    # Move to Done
                    dest_path = self.done / filepath.name
                    filepath.rename(dest_path)
                    self.log(f'Tweet posted, moved to Done: {dest_path.name}')
                else:
                    self.log(f'Tweet failed, keeping in Approved: {filepath.name}')

                results.append(result)

            except Exception as e:
                self.log(f'Error processing {filepath.name}: {e}')
                results.append({'error': str(e), 'source_file': filepath.name})

        return results

    def generate_tweet_ideas(self, business_goals_path: Optional[Path] = None) -> List[str]:
        """Generate tweet ideas based on business goals."""
        ideas = []

        # Tech/business tweet templates
        templates = [
            "🚀 Just shipped a new feature! Automation is key to productivity. #AI #Automation #Tech",
            "Monday motivation: The best time to automate was yesterday. The second best time is now. 💪 #MondayMotivation",
            "Working on something exciting with AI agents. The future of work is here! 🤖 #AI #FutureOfWork",
            "Client success tip: Communication + Delivery = Happy Clients ✅ #Business #ClientSuccess",
            "Grateful for the opportunity to build tools that make a difference. 🙏 #Gratitude #Tech",
            "Hot take: If you're doing it manually more than twice, automate it. 🔄 #Automation #Productivity",
            "Building in public is the best way to learn. Share your journey! 📈 #BuildInPublic #Startup",
            "AI isn't replacing humans - it's amplifying human potential. 🧠✨ #AI #Innovation"
        ]

        # Try to read business goals for context
        if business_goals_path and business_goals_path.exists():
            try:
                goals_content = business_goals_path.read_text(encoding='utf-8')
                if 'Active Projects' in goals_content:
                    ideas.append(f"Excited to share progress on our active projects! More details coming soon. #Projects #Innovation")
            except:
                pass

        ideas.extend(templates)
        return ideas


# Import timedelta for the approval request
from datetime import timedelta


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Twitter/X Poster for AI Employee')
    parser.add_argument('action', choices=['post', 'create-draft', 'process-approved', 'generate-ideas'],
                       help='Action to perform')
    parser.add_argument('--message', '-m', type=str, help='Message to post')
    parser.add_argument('--date', '-d', type=str, help='Scheduled date (ISO format)')
    parser.add_argument('--vault', '-v', type=str, default='.', help='Path to vault')

    args = parser.parse_args()

    vault_path = Path(args.vault).resolve()
    if not vault_path.exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    poster = TwitterPoster(vault_path)

    if args.action == 'post':
        if not args.message:
            print('Error: --message required for post action')
            sys.exit(1)
        result = poster.post_tweet(args.message)
        print(json.dumps(result, indent=2))

    elif args.action == 'create-draft':
        if not args.message:
            print('Error: --message required for create-draft action')
            sys.exit(1)
        filepath = poster.create_approval_request(args.message, args.date)
        print(f'Approval request created: {filepath}')

    elif args.action == 'process-approved':
        results = poster.process_approved_posts()
        print(f'Processed {len(results)} approved tweet(s)')
        for result in results:
            print(json.dumps(result, indent=2))

    elif args.action == 'generate-ideas':
        business_goals = vault_path / 'Business_Goals.md'
        ideas = poster.generate_tweet_ideas(business_goals)
        print(f'Generated {len(ideas)} tweet idea(s):\n')
        for i, idea in enumerate(ideas, 1):
            print(f'{i}. {idea}\n')


if __name__ == '__main__':
    main()
