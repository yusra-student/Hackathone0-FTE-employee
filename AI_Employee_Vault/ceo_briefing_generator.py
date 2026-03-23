#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Weekly CEO Briefing Generator - Gold Tier Feature

Generates comprehensive weekly business briefings including:
- Revenue summary
- Task completion analysis
- Bottleneck identification
- Subscription audit
- Proactive recommendations

Usage:
    python ceo_briefing_generator.py /path/to/AI_Employee_Vault
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

# Import audit logger
try:
    from audit_logger import AuditLogger
except ImportError:
    # Add parent directory to path
    sys.path.insert(0, str(Path(__file__).parent))
    from audit_logger import AuditLogger


class CEOBriefingGenerator:
    """Generates weekly CEO briefings with business insights."""

    def __init__(self, vault_path: str):
        """
        Initialize the briefing generator.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path).resolve()
        self.briefings_dir = self.vault_path / 'Briefings'
        self.accounting_dir = self.vault_path / 'Accounting'
        self.done_dir = self.vault_path / 'Done'
        self.plans_dir = self.vault_path / 'Plans'
        self.logs_dir = self.vault_path / 'Logs'
        self.business_goals_file = self.vault_path / 'Business_Goals.md'
        self.dashboard_file = self.vault_path / 'Dashboard.md'

        # Ensure directories exist
        self.briefings_dir.mkdir(parents=True, exist_ok=True)

        # Initialize audit logger
        self.audit_logger = AuditLogger(vault_path)

        # Subscription patterns for auto-detection
        self.subscription_patterns = {
            'netflix.com': 'Netflix',
            'spotify.com': 'Spotify',
            'adobe.com': 'Adobe Creative Cloud',
            'notion.so': 'Notion',
            'slack.com': 'Slack',
            'github.com': 'GitHub',
            'microsoft.com': 'Microsoft 365',
            'google.com': 'Google Workspace',
            'zoom.us': 'Zoom',
            'dropbox.com': 'Dropbox',
            'aws.amazon.com': 'Amazon Web Services',
            'heroku.com': 'Heroku',
            'vercel.com': 'Vercel',
            'stripe.com': 'Stripe',
            'mailchimp.com': 'Mailchimp'
        }

    def generate_weekly_briefing(self, week_start: Optional[datetime] = None) -> Path:
        """
        Generate comprehensive weekly CEO briefing.

        Args:
            week_start: Start of week (Monday), defaults to last Monday

        Returns:
            Path to generated briefing file
        """
        if week_start is None:
            # Get last Monday
            today = datetime.now()
            days_since_monday = today.weekday()
            week_start = today - timedelta(days=days_since_monday, weeks=1)
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)

        week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)

        print(f'Generating Weekly Briefing...')
        print(f'Period: {week_start.strftime("%Y-%m-%d")} to {week_end.strftime("%Y-%m-%d")}')

        # Gather data
        completed_tasks = self._get_completed_tasks(week_start, week_end)
        revenue_data = self._analyze_revenue(week_start, week_end)
        subscriptions = self._audit_subscriptions(week_start, week_end)
        bottlenecks = self._identify_bottlenecks(week_start, week_end)
        business_goals = self._load_business_goals()

        # Generate briefing content
        briefing_content = self._create_briefing_content(
            week_start=week_start,
            week_end=week_end,
            completed_tasks=completed_tasks,
            revenue_data=revenue_data,
            subscriptions=subscriptions,
            bottlenecks=bottlenecks,
            business_goals=business_goals
        )

        # Save briefing
        filename = f'{week_end.strftime("%Y-%m-%d")}_Weekly_CEO_Briefing.md'
        briefing_file = self.briefings_dir / filename
        briefing_file.write_text(briefing_content, encoding='utf-8')

        print(f'Briefing saved to: {briefing_file.name}')

        # Log the action
        self.audit_logger.log_action(
            action_type='briefing_generated',
            actor='ceo_briefing_generator',
            target=str(briefing_file),
            parameters={
                'week_start': week_start.isoformat(),
                'week_end': week_end.isoformat(),
                'tasks_completed': len(completed_tasks),
                'revenue': revenue_data.get('total', 0)
            },
            result='success'
        )

        return briefing_file

    def _get_completed_tasks(self, week_start: datetime, week_end: datetime) -> List[Dict]:
        """Get tasks completed during the week."""
        tasks = []

        if not self.done_dir.exists():
            return tasks

        for filepath in self.done_dir.glob('*.md'):
            try:
                mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
                if week_start <= mtime <= week_end:
                    content = filepath.read_text(encoding='utf-8')

                    # Extract metadata from frontmatter
                    task_info = {
                        'filename': filepath.name,
                        'completed_at': mtime.isoformat(),
                        'type': 'unknown'
                    }

                    # Parse frontmatter
                    if content.startswith('---'):
                        end_frontmatter = content.find('---', 3)
                        if end_frontmatter > 0:
                            frontmatter = content[4:end_frontmatter]
                            for line in frontmatter.split('\n'):
                                if ':' in line:
                                    key, value = line.split(':', 1)
                                    task_info[key.strip()] = value.strip()

                    tasks.append(task_info)

            except Exception as e:
                print(f'Error processing {filepath.name}: {e}')

        return tasks

    def _analyze_revenue(self, week_start: datetime, week_end: datetime) -> Dict:
        """Analyze revenue for the week."""
        revenue_data = {
            'total': 0.0,
            'transactions': [],
            'by_source': {},
            'invoices_sent': 0,
            'invoices_paid': 0
        }

        # Look for transaction files in Accounting
        if self.accounting_dir.exists():
            for filepath in self.accounting_dir.glob('*.md'):
                try:
                    content = filepath.read_text(encoding='utf-8')

                    # Simple parsing - look for amount patterns
                    import re
                    amount_matches = re.findall(r'\$?(\d+(?:\.\d{2})?)', content)

                    for amount_str in amount_matches:
                        amount = float(amount_str)
                        if amount > 0:
                            revenue_data['total'] += amount
                            revenue_data['transactions'].append({
                                'file': filepath.name,
                                'amount': amount
                            })

                except Exception as e:
                    print(f'Error analyzing {filepath.name}: {e}')

        # Also check audit logs for payment actions
        try:
            audit_entries = self.audit_logger.get_actions_by_type('payment', days=7)
            for entry in audit_entries:
                entry_time = datetime.fromisoformat(entry['timestamp'])
                if week_start <= entry_time <= week_end:
                    if entry.get('result') == 'success':
                        amount = entry.get('parameters', {}).get('amount', 0)
                        if isinstance(amount, (int, float)):
                            revenue_data['total'] += amount
                            revenue_data['transactions'].append({
                                'source': 'audit_log',
                                'amount': amount,
                                'target': entry.get('target', '')
                            })
        except:
            pass

        return revenue_data

    def _audit_subscriptions(self, week_start: datetime, week_end: datetime) -> List[Dict]:
        """Audit subscriptions and identify unused/expensive ones."""
        flagged_subscriptions = []

        # Check audit logs for subscription payments
        try:
            all_actions = self.audit_logger.get_actions_by_type('payment', days=30)

            subscription_usage = {}

            for entry in all_actions:
                target = entry.get('target', '').lower()
                parameters = entry.get('parameters', {})
                amount = parameters.get('amount', 0)

                # Check if matches any subscription pattern
                for pattern, name in self.subscription_patterns.items():
                    if pattern in target:
                        if name not in subscription_usage:
                            subscription_usage[name] = {
                                'name': name,
                                'pattern': pattern,
                                'total_cost': 0,
                                'payments': [],
                                'last_used': entry.get('timestamp', '')
                            }

                        subscription_usage[name]['total_cost'] += float(amount) if isinstance(amount, (int, float)) else 0
                        subscription_usage[name]['payments'].append({
                            'date': entry.get('timestamp', ''),
                            'amount': amount
                        })

            # Flag subscriptions for review
            for sub_name, sub_data in subscription_usage.items():
                flag_reasons = []

                # Flag if cost > $50/month
                if sub_data['total_cost'] > 50:
                    flag_reasons.append(f'High cost: ${sub_data["total_cost"]:.2f}/month')

                # Flag if only 1 payment in 30 days (might be unused)
                if len(sub_data['payments']) == 1:
                    flag_reasons.append('Only 1 payment in 30 days - verify usage')

                if flag_reasons:
                    flagged_subscriptions.append({
                        'name': sub_name,
                        'total_cost': sub_data['total_cost'],
                        'payment_count': len(sub_data['payments']),
                        'reasons': flag_reasons
                    })

        except Exception as e:
            print(f'Error auditing subscriptions: {e}')

        return flagged_subscriptions

    def _identify_bottlenecks(self, week_start: datetime, week_end: datetime) -> List[Dict]:
        """Identify bottlenecks and delays."""
        bottlenecks = []

        # Check for tasks that took too long
        if self.plans_dir.exists():
            for filepath in self.plans_dir.glob('*.md'):
                try:
                    content = filepath.read_text(encoding='utf-8')
                    mtime = datetime.fromtimestamp(filepath.stat().st_mtime)

                    # Check if plan is still pending
                    if 'status: pending' in content.lower() or 'status: in_progress' in content.lower():
                        # Task is still not done
                        age_days = (datetime.now() - mtime).days

                        if age_days > 3:
                            bottlenecks.append({
                                'type': 'stalled_task',
                                'task': filepath.name,
                                'age_days': age_days,
                                'severity': 'high' if age_days > 7 else 'medium',
                                'recommendation': f'Review task - stalled for {age_days} days'
                            })

                except Exception as e:
                    print(f'Error analyzing {filepath.name}: {e}')

        # Check for pending approvals
        pending_approval_dir = self.vault_path / 'Pending_Approval'
        if pending_approval_dir.exists():
            for filepath in pending_approval_dir.glob('*.md'):
                try:
                    mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
                    age_days = (datetime.now() - mtime).days

                    if age_days > 2:
                        bottlenecks.append({
                            'type': 'pending_approval',
                            'task': filepath.name,
                            'age_days': age_days,
                            'severity': 'high' if age_days > 5 else 'medium',
                            'recommendation': f'Approval waiting for {age_days} days'
                        })

                except Exception as e:
                    print(f'Error analyzing {filepath.name}: {e}')

        return bottlenecks

    def _load_business_goals(self) -> Dict:
        """Load business goals for reference."""
        goals = {
            'revenue_target': 10000,
            'active_projects': [],
            'metrics': {}
        }

        if self.business_goals_file.exists():
            try:
                content = self.business_goals_file.read_text(encoding='utf-8')

                # Extract revenue target
                import re
                match = re.search(r'Monthly goal:.*?\$(\d+)', content)
                if match:
                    goals['revenue_target'] = float(match.group(1))

                # Extract active projects
                if 'Active Projects' in content:
                    projects_section = content.split('Active Projects')[1].split('##')[0]
                    for line in projects_section.split('\n'):
                        if line.strip().startswith(('1.', '2.', '3.', '-')):
                            goals['active_projects'].append(line.strip())

            except Exception as e:
                print(f'Error loading business goals: {e}')

        return goals

    def _create_briefing_content(
        self,
        week_start: datetime,
        week_end: datetime,
        completed_tasks: List[Dict],
        revenue_data: Dict,
        subscriptions: List[Dict],
        bottlenecks: List[Dict],
        business_goals: Dict
    ) -> str:
        """Create the full briefing markdown content."""

        # Calculate metrics
        total_tasks = len(completed_tasks)
        total_revenue = revenue_data.get('total', 0)
        revenue_target = business_goals.get('revenue_target', 10000)
        revenue_progress = (total_revenue / revenue_target) * 100 if revenue_target > 0 else 0

        # Determine status emojis
        revenue_emoji = '✓' if revenue_progress >= 50 else '⚠' if revenue_progress >= 25 else '✗'
        tasks_emoji = '✓' if total_tasks >= 15 else '⚠' if total_tasks >= 10 else '✗'

        content = f'''---
generated: {datetime.now().isoformat()}
period: Weekly Briefing
week_start: {week_start.strftime('%Y-%m-%d')}
week_end: {week_end.strftime('%Y-%m-%d')}
type: ceo_briefing
---

# Weekly CEO Briefing

**Week of:** {week_start.strftime('%B %d, %Y')} - {week_end.strftime('%B %d, %Y')}

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## Executive Summary

{self._generate_executive_summary(total_tasks, total_revenue, revenue_progress, bottlenecks)}

---

## Key Metrics

| Metric | This Week | Target | Status |
|--------|-----------|--------|--------|
| Tasks Completed | {total_tasks} | 15 | {tasks_emoji} |
| Revenue | ${total_revenue:,.2f} | ${revenue_target:,.2f} | {revenue_emoji} |
| Revenue Progress | {revenue_progress:.1f}% | 100% | {revenue_emoji} |
| Bottlenecks | {len(bottlenecks)} | 0 | {'⚠' if bottlenecks else '✓'} |
| Flagged Subscriptions | {len(subscriptions)} | 0 | {'⚠' if subscriptions else '✓'} |

---

## Revenue Analysis

### Summary
- **Total Revenue:** ${total_revenue:,.2f}
- **Monthly Target:** ${revenue_target:,.2f}
- **Progress:** {revenue_progress:.1f}%
- **Transactions:** {len(revenue_data.get('transactions', []))}

### Revenue Trend
<!-- AI to add chart or trend analysis -->

---

## Completed Tasks This Week

**Total:** {total_tasks} tasks completed

"""

        # Add completed tasks table
        if completed_tasks:
            content += '''| Task | Type | Completed |
|------|------|-----------|
'''
            for task in completed_tasks[:20]:  # Limit to 20
                task_name = task.get('filename', 'Unknown')[:50]
                task_type = task.get('type', 'general')
                completed_at = task.get('completed_at', '')[:10]
                content += f'| {task_name} | {task_type} | {completed_at} |\n'

            if len(completed_tasks) > 20:
                content += f'\n*... and {len(completed_tasks) - 20} more tasks*\n'
        else:
            content += '*No tasks completed this week*\n'

        content += f'''
---

## Bottlenecks Identified

"""

        if bottlenecks:
            content += '''| Type | Task | Age (Days) | Severity | Recommendation |
|------|------|------------|----------|----------------|
'''
            for bottleneck in bottlenecks:
                severity_emoji = '🔴' if bottleneck['severity'] == 'high' else '🟡'
                content += f"| {bottleneck['type']} | {bottleneck['task'][:30]} | {bottleneck['age_days']} | {severity_emoji} | {bottleneck['recommendation']} |\n"
        else:
            content += '*No bottlenecks identified - great job!*\n'

        content += f'''
---

## Subscription Audit

### Flagged for Review

"""

        if subscriptions:
            for sub in subscriptions:
                content += f'''### {sub['name']}
- **Total Cost:** ${sub['total_cost']:.2f}/month
- **Payments:** {sub['payment_count']}
- **Issues:** {', '.join(sub['reasons'])}
- **Action:** [ ] Review usage [ ] Consider cancellation [ ] Keep

'''
        else:
            content += '*No subscriptions flagged - all clear!*\n'

        content += f'''
---

## Recommendations for Next Week

{self._generate_recommendations(total_tasks, total_revenue, revenue_progress, bottlenecks, subscriptions)}

---

## CEO Action Items

- [ ] Review and approve flagged subscriptions
- [ ] Address high-severity bottlenecks
- [ ] Review revenue progress vs. target
- [ ] Set priorities for next week
- [ ] Approve pending items in /Pending_Approval

---

## Appendix: Detailed Data

### Audit Log Summary
- Total actions logged: {self._get_total_audit_actions()}
- Success rate: {self._get_success_rate()}%
- Errors: {self._get_error_count()}

---
*Generated by AI Employee v0.1 (Gold Tier)*
*Comprehensive Audit Logging Enabled*
'''

        return content

    def _generate_executive_summary(self, tasks: int, revenue: float, progress: float, bottlenecks: List) -> str:
        """Generate executive summary text."""
        if progress >= 75 and not bottlenecks:
            return "Excellent week! Revenue is well ahead of target and no bottlenecks detected. Keep up the great work!"
        elif progress >= 50 and len(bottlenecks) <= 2:
            return f"Solid week with revenue at {progress:.1f}% of target. {len(bottlenecks)} bottleneck(s) identified for review."
        elif progress >= 25:
            return f"Mixed week. Revenue at {progress:.1f}% of target. {len(bottlenecks)} bottleneck(s) need attention to improve performance."
        else:
            return f"Challenging week with revenue at {progress:.1f}% of target. Immediate attention needed on {len(bottlenecks)} bottleneck(s)."

    def _generate_recommendations(self, tasks: int, revenue: float, progress: float,
                                  bottlenecks: List, subscriptions: List) -> str:
        """Generate recommendations based on data."""
        recommendations = []

        if progress < 50:
            recommendations.append("1. **Revenue Focus:** Consider reaching out to pending clients or launching a promotion")

        if len(bottlenecks) > 0:
            high_severity = [b for b in bottlenecks if b['severity'] == 'high']
            if high_severity:
                recommendations.append(f"2. **Urgent:** Address {len(high_severity)} high-severity bottleneck(s) immediately")

        if len(subscriptions) > 0:
            total_waste = sum(s['total_cost'] for s in subscriptions)
            recommendations.append(f"3. **Cost Savings:** Review {len(subscriptions)} flagged subscription(s) - potential ${total_waste:.2f}/month savings")

        if tasks < 10:
            recommendations.append("4. **Productivity:** Consider batching similar tasks or automating repetitive work")

        if not recommendations:
            return "All systems running smoothly! Continue current strategies and monitor for opportunities."

        return '\n'.join(recommendations)

    def _get_total_audit_actions(self) -> int:
        """Get total audit actions count."""
        try:
            metrics = self.audit_logger.get_metrics()
            return metrics.get('total_actions', 0)
        except:
            return 0

    def _get_success_rate(self) -> float:
        """Get success rate percentage."""
        try:
            metrics = self.audit_logger.get_metrics()
            by_result = metrics.get('actions_by_result', {})
            total = sum(by_result.values())
            if total > 0:
                success = by_result.get('success', 0)
                return (success / total) * 100
        except:
            pass
        return 0.0

    def _get_error_count(self) -> int:
        """Get error count."""
        try:
            metrics = self.audit_logger.get_metrics()
            return metrics.get('errors_today', 0)
        except:
            return 0


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('CEO Briefing Generator - Gold Tier Feature')
        print('=' * 60)
        print('Usage: python ceo_briefing_generator.py <vault_path>')
        print('Example: python ceo_briefing_generator.py ./AI_Employee_Vault')
        print('')
        print('This generates a comprehensive weekly CEO briefing including:')
        print('- Revenue analysis')
        print('- Task completion summary')
        print('- Bottleneck identification')
        print('- Subscription audit')
        print('- Proactive recommendations')
        sys.exit(1)

    vault_path = sys.argv[1]

    if not Path(vault_path).exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    generator = CEOBriefingGenerator(vault_path)
    briefing_file = generator.generate_weekly_briefing()

    print(f'\nBriefing generated successfully!')
    print(f'Saved to: {briefing_file}')


if __name__ == '__main__':
    main()
