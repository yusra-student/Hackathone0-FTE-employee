#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Facebook/Instagram Poster - Gold Tier Feature

Posts updates to Facebook and Instagram with approval workflow.

Setup Requirements:
1. Create Facebook App at https://developers.facebook.com/
2. Get App ID, App Secret, Page Access Token, Instagram Business Account ID
3. Store in .env file

Usage:
    python facebook_poster.py create-draft -m "Your message here"
    python facebook_poster.py post -m "Your message here" -p facebook
    python facebook_poster.py post -m "Your message here" -p instagram
    python facebook_poster.py process-approved
"""

import os
import sys
import json
import requests
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from dotenv import load_dotenv

load_dotenv()


class FacebookInstagramPoster:
    """Posts updates to Facebook and Instagram."""

    def __init__(self, vault_path: str):
        """
        Initialize the Facebook/Instagram poster.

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

        # Facebook/Instagram API credentials
        self.app_id = os.getenv('FACEBOOK_APP_ID')
        self.app_secret = os.getenv('FACEBOOK_APP_SECRET')
        self.page_access_token = os.getenv('FACEBOOK_PAGE_ACCESS_TOKEN')
        self.instagram_business_account_id = os.getenv('INSTAGRAM_BUSINESS_ACCOUNT_ID')

        # API endpoints
        self.graph_api_base = 'https://graph.facebook.com/v18.0'

        # Logging
        self.log_file = self.logs_dir / f'facebook_instagram_{datetime.now().strftime("%Y%m%d")}.log'

    def log(self, message: str):
        """Log a message."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] {message}'
        print(log_message)

        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

    def post_to_facebook(self, message: str, link: Optional[str] = None,
                         photo_url: Optional[str] = None) -> Dict:
        """
        Post to Facebook Page.

        Args:
            message: Post message
            link: Optional link to share
            photo_url: Optional photo URL

        Returns:
            Result dict with success status and post ID
        """
        if not self.page_access_token:
            return {'error': 'Facebook Page Access Token not configured'}

        endpoint = f'{self.graph_api_base}/me/feed'

        params = {
            'message': message,
            'access_token': self.page_access_token
        }

        if link:
            params['link'] = link
        if photo_url:
            params['picture'] = photo_url

        try:
            response = requests.post(endpoint, params=params, timeout=30)
            response.raise_for_status()
            result = response.json()

            if 'id' in result:
                self.log(f'Facebook post created successfully! ID: {result["id"]}')
                return {
                    'success': True,
                    'post_id': result['id'],
                    'platform': 'facebook',
                    'posted_at': datetime.now().isoformat()
                }
            else:
                return {'error': f'Unexpected response: {result}'}

        except Exception as e:
            error_msg = f'Error posting to Facebook: {str(e)}'
            self.log(error_msg)
            return {'error': error_msg}

    def post_to_instagram(self, caption: str, image_url: str) -> Dict:
        """
        Post to Instagram Business Account.

        Args:
            caption: Post caption
            image_url: URL of image to post

        Returns:
            Result dict with success status and media ID
        """
        if not self.instagram_business_account_id or not self.page_access_token:
            return {'error': 'Instagram credentials not configured'}

        try:
            # Step 1: Create media container
            container_endpoint = f'{self.graph_api_base}/{self.instagram_business_account_id}/media'
            container_params = {
                'image_url': image_url,
                'caption': caption,
                'access_token': self.page_access_token
            }

            container_response = requests.post(container_endpoint, params=container_params, timeout=30)
            container_response.raise_for_status()
            container_result = container_response.json()

            if 'id' not in container_result:
                return {'error': f'Failed to create media container: {container_result}'}

            creation_id = container_result['id']

            # Step 2: Publish the media
            publish_endpoint = f'{self.graph_api_base}/{self.instagram_business_account_id}/media_publish'
            publish_params = {
                'creation_id': creation_id,
                'access_token': self.page_access_token
            }

            publish_response = requests.post(publish_endpoint, params=publish_params, timeout=30)
            publish_response.raise_for_status()
            publish_result = publish_response.json()

            if 'id' in publish_result:
                self.log(f'Instagram post created successfully! ID: {publish_result["id"]}')
                return {
                    'success': True,
                    'post_id': publish_result['id'],
                    'platform': 'instagram',
                    'posted_at': datetime.now().isoformat()
                }
            else:
                return {'error': f'Failed to publish: {publish_result}'}

        except Exception as e:
            error_msg = f'Error posting to Instagram: {str(e)}'
            self.log(error_msg)
            return {'error': error_msg}

    def create_approval_request(self, message: str, platform: str = 'facebook',
                                scheduled_time: Optional[str] = None,
                                image_url: Optional[str] = None) -> Path:
        """
        Create an approval request for a social media post.

        Args:
            message: Post message/caption
            platform: 'facebook', 'instagram', or 'both'
            scheduled_time: Optional scheduled time
            image_url: Optional image URL (required for Instagram)

        Returns:
            Path to approval request file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'SOCIAL_POST_{platform.upper()}_{timestamp}.md'
        filepath = self.pending_approval / filename

        scheduled_info = f'\n**Scheduled Time:** {scheduled_time}' if scheduled_time else ''
        image_info = f'\n**Image URL:** {image_url}' if image_url else ''

        content = f'''---
type: social_media_post_request
platform: {platform}
created: {datetime.now().isoformat()}
status: pending
scheduled: {"true" if scheduled_time else "false"}
expires: {(datetime.now() + timedelta(days=1)).isoformat()}
---

# Social Media Post Approval Request

**Platform:** {platform.title()}
**Created:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{scheduled_info}{image_info}
## Post Content

{message}

## To Approve
Move this file to the `/Approved` folder to publish this post.

## To Reject
Move this file to the `/Rejected` folder to discard this post.

## Notes
- Posts are public visibility
- Instagram requires an image
- Facebook supports links and photos

---
*Created by FacebookInstagramPoster*
'''

        filepath.write_text(content, encoding='utf-8')
        self.log(f'Approval request created: {filepath.name}')

        return filepath

    def process_approved_posts(self) -> List[Dict]:
        """Process all approved social media post requests."""
        results = []

        if not self.approved.exists():
            return results

        approved_files = list(self.approved.glob('SOCIAL_POST_*.md'))

        for filepath in approved_files:
            try:
                content = filepath.read_text(encoding='utf-8')

                # Extract metadata from frontmatter
                platform = 'facebook'
                if 'platform: instagram' in content.lower():
                    platform = 'instagram'
                elif 'platform: both' in content.lower():
                    platform = 'both'

                # Extract post content
                start_marker = '## Post Content\n\n'
                end_marker = '\n\n## To Approve'

                start_idx = content.find(start_marker)
                end_idx = content.find(end_marker)

                if start_idx == -1 or end_idx == -1:
                    self.log(f'Could not parse post from {filepath.name}')
                    continue

                post_text = content[start_idx + len(start_marker):end_idx].strip()

                # Extract image URL if present
                image_url = None
                image_match = [line for line in content.split('\n') if '**Image URL:**' in line]
                if image_match:
                    image_url = image_match[0].split('**Image URL:**')[1].strip()

                # Post to selected platform(s)
                self.log(f'Processing approved {platform} post from {filepath.name}')

                if platform in ['facebook', 'both']:
                    result = self.post_to_facebook(post_text, photo_url=image_url)
                    result['platform'] = 'facebook'
                    result['source_file'] = filepath.name
                    results.append(result)

                if platform in ['instagram', 'both']:
                    if image_url:
                        result = self.post_to_instagram(post_text, image_url)
                        result['platform'] = 'instagram'
                        result['source_file'] = filepath.name
                        results.append(result)
                    else:
                        results.append({
                            'error': 'Instagram post requires image_url',
                            'platform': 'instagram',
                            'source_file': filepath.name
                        })

                # Move to Done if all posts successful
                if all(r.get('success', False) for r in results if r.get('source_file') == filepath.name):
                    dest_path = self.done / filepath.name
                    filepath.rename(dest_path)
                    self.log(f'Post(s) published, moved to Done: {dest_path.name}')

            except Exception as e:
                self.log(f'Error processing {filepath.name}: {e}')
                results.append({'error': str(e), 'source_file': filepath.name})

        return results

    def generate_post_ideas(self, business_goals_path: Optional[Path] = None) -> List[Dict]:
        """Generate post ideas for Facebook/Instagram."""
        ideas = []

        # Facebook post ideas (longer form)
        facebook_templates = [
            {
                'type': 'facebook',
                'content': "🚀 Exciting news! We're leveraging AI to transform how businesses operate. Automation isn't just about efficiency - it's about unlocking human potential. What's your automation journey? Share below! 👇\n\n#AI #Automation #BusinessTransformation #Innovation",
                'has_image': False
            },
            {
                'type': 'facebook',
                'content': "Monday Motivation 💪\n\nThe best investment you can make is in automation. Every hour spent automating today saves hours of manual work tomorrow.\n\nWhat are you automating this week?\n\n#MondayMotivation #Productivity #Automation",
                'has_image': True
            },
            {
                'type': 'facebook',
                'content': "📊 Business insight: Companies that automate routine tasks see 40% productivity gains.\n\nAre you part of that statistic yet?\n\n#BusinessGrowth #Automation #Productivity #TechTips",
                'has_image': True
            }
        ]

        # Instagram post ideas (visual-focused)
        instagram_templates = [
            {
                'type': 'instagram',
                'content': "Building the future, one automation at a time 🤖✨\n\n#AI #TechLife #Innovation #FutureOfWork #Automation",
                'has_image': True,
                'image_suggestion': 'Office setup or code screenshot'
            },
            {
                'type': 'instagram',
                'content': "Monday vibes: Coffee + Code + Automation ☕💻\n\n#MondayMotivation #DeveloperLife #Coding #TechCommunity",
                'has_image': True,
                'image_suggestion': 'Coffee and laptop photo'
            },
            {
                'type': 'instagram',
                'content': "When your automation script works perfectly on the first try 🎉\n\n#DeveloperMemes #Coding #Automation #TechHumor",
                'has_image': True,
                'image_suggestion': 'Celebration or funny tech meme'
            }
        ]

        ideas.extend(facebook_templates)
        ideas.extend(instagram_templates)

        # Try to read business goals for context
        if business_goals_path and business_goals_path.exists():
            try:
                goals_content = business_goals_path.read_text(encoding='utf-8')
                if 'Active Projects' in goals_content:
                    ideas.append({
                        'type': 'facebook',
                        'content': "Excited to share updates on our active projects! Big things coming soon. Stay tuned! 🎯\n\n#Projects #Innovation #ComingSoon",
                        'has_image': True
                    })
            except:
                pass

        return ideas


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Facebook/Instagram Poster for AI Employee')
    parser.add_argument('action', choices=['post', 'create-draft', 'process-approved', 'generate-ideas'],
                       help='Action to perform')
    parser.add_argument('--message', '-m', type=str, help='Message to post')
    parser.add_argument('--platform', '-p', choices=['facebook', 'instagram', 'both'],
                       default='facebook', help='Platform to post to')
    parser.add_argument('--image', '-i', type=str, help='Image URL (required for Instagram)')
    parser.add_argument('--date', '-d', type=str, help='Scheduled date (ISO format)')
    parser.add_argument('--vault', '-v', type=str, default='.', help='Path to vault')

    args = parser.parse_args()

    vault_path = Path(args.vault).resolve()
    if not vault_path.exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    poster = FacebookInstagramPoster(vault_path)

    if args.action == 'post':
        if not args.message:
            print('Error: --message required for post action')
            sys.exit(1)

        if args.platform == 'instagram' and not args.image:
            print('Error: --image required for Instagram posts')
            sys.exit(1)

        if args.platform == 'facebook':
            result = poster.post_to_facebook(args.message, photo_url=args.image)
        else:
            result = poster.post_to_instagram(args.message, args.image)

        print(json.dumps(result, indent=2))

    elif args.action == 'create-draft':
        if not args.message:
            print('Error: --message required for create-draft action')
            sys.exit(1)

        filepath = poster.create_approval_request(
            args.message,
            args.platform,
            args.date,
            args.image
        )
        print(f'Approval request created: {filepath}')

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
            print(f'{i}. [{idea["type"]}] {idea["content"][:100]}...\n')


if __name__ == '__main__':
    main()
