#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Audit Logger - Gold Tier Feature

Provides detailed logging for all AI Employee actions with:
- JSON structured logging
- Action categorization
- Performance metrics
- Error tracking
- Compliance reporting

Usage:
    from audit_logger import AuditLogger
    
    logger = AuditLogger(vault_path)
    logger.log_action(
        action_type='email_send',
        actor='ai_employee',
        target='client@example.com',
        parameters={'subject': 'Invoice #123'},
        result='success'
    )
"""

import os
import sys
import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List


class AuditLogger:
    """Comprehensive audit logging for AI Employee."""

    def __init__(self, vault_path: str):
        """
        Initialize the audit logger.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path).resolve()
        self.logs_dir = self.vault_path / 'Logs'
        self.audit_dir = self.logs_dir / 'Audit'
        self.errors_dir = self.logs_dir / 'Errors'

        # Ensure directories exist
        for directory in [self.logs_dir, self.audit_dir, self.errors_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Daily log files
        self.current_date = datetime.now().strftime('%Y-%m-%d')
        self.audit_log_file = self.audit_dir / f'audit_{self.current_date}.json'
        self.error_log_file = self.errors_dir / f'errors_{self.current_date}.json'

        # Initialize log files if they don't exist
        self._init_log_file(self.audit_log_file)
        self._init_log_file(self.error_log_file)

        # Metrics cache
        self.metrics_file = self.audit_dir / 'metrics.json'
        self._init_metrics()

    def _init_log_file(self, filepath: Path):
        """Initialize a log file with empty array if it doesn't exist."""
        if not filepath.exists():
            filepath.write_text('[]', encoding='utf-8')

    def _init_metrics(self):
        """Initialize metrics file."""
        if not self.metrics_file.exists():
            initial_metrics = {
                'total_actions': 0,
                'actions_by_type': {},
                'actions_by_result': {},
                'errors_today': 0,
                'last_updated': datetime.now().isoformat()
            }
            self.metrics_file.write_text(json.dumps(initial_metrics, indent=2), encoding='utf-8')

    def _load_log(self, filepath: Path) -> List[Dict]:
        """Load log entries from file."""
        try:
            content = filepath.read_text(encoding='utf-8')
            return json.loads(content) if content else []
        except:
            return []

    def _save_log(self, filepath: Path, entries: List[Dict]):
        """Save log entries to file."""
        filepath.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding='utf-8')

    def _generate_action_id(self, action_type: str, timestamp: str) -> str:
        """Generate unique action ID."""
        unique_string = f"{action_type}:{timestamp}:{os.urandom(4).hex()}"
        return hashlib.sha256(unique_string.encode()).hexdigest()[:16]

    def log_action(
        self,
        action_type: str,
        actor: str,
        target: str,
        parameters: Optional[Dict] = None,
        result: str = 'success',
        approval_status: str = 'auto',
        approved_by: Optional[str] = None,
        duration_ms: Optional[int] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Log an action to the audit log.

        Args:
            action_type: Type of action (email_send, payment, social_post, etc.)
            actor: Who performed the action (ai_employee, human, gmail_watcher, etc.)
            target: Target of the action (email address, payment recipient, etc.)
            parameters: Action parameters/details
            result: Result (success, failed, partial)
            approval_status: Approval status (auto, approved, rejected, pending)
            approved_by: Who approved (human, system, None)
            duration_ms: Action duration in milliseconds
            metadata: Additional metadata

        Returns:
            Action ID for reference
        """
        timestamp = datetime.now().isoformat()
        action_id = self._generate_action_id(action_type, timestamp)

        log_entry = {
            'action_id': action_id,
            'timestamp': timestamp,
            'action_type': action_type,
            'actor': actor,
            'target': target,
            'parameters': parameters or {},
            'result': result,
            'approval_status': approval_status,
            'approved_by': approved_by,
            'duration_ms': duration_ms,
            'metadata': metadata or {}
        }

        # Add to audit log
        audit_entries = self._load_log(self.audit_log_file)
        audit_entries.append(log_entry)
        self._save_log(self.audit_log_file, audit_entries)

        # Update metrics
        self._update_metrics(action_type, result)

        # If error, also log to error log
        if result == 'failed':
            self._log_error(log_entry)

        return action_id

    def _log_error(self, entry: Dict):
        """Log error to error log."""
        error_entry = {
            'timestamp': entry['timestamp'],
            'action_id': entry['action_id'],
            'action_type': entry['action_type'],
            'actor': entry['actor'],
            'error_details': entry.get('metadata', {}).get('error', 'Unknown error'),
            'stack_trace': entry.get('metadata', {}).get('stack_trace', ''),
            'severity': entry.get('metadata', {}).get('severity', 'error')
        }

        error_entries = self._load_log(self.error_log_file)
        error_entries.append(error_entry)
        self._save_log(self.error_log_file, error_entries)

    def _update_metrics(self, action_type: str, result: str):
        """Update action metrics."""
        metrics = json.loads(self.metrics_file.read_text(encoding='utf-8'))

        metrics['total_actions'] += 1
        metrics['last_updated'] = datetime.now().isoformat()

        # Update actions by type
        if action_type not in metrics['actions_by_type']:
            metrics['actions_by_type'][action_type] = 0
        metrics['actions_by_type'][action_type] += 1

        # Update actions by result
        if result not in metrics['actions_by_result']:
            metrics['actions_by_result'][result] = 0
        metrics['actions_by_result'][result] += 1

        # Update errors today
        if result == 'failed':
            metrics['errors_today'] += 1

        self.metrics_file.write_text(json.dumps(metrics, indent=2), encoding='utf-8')

    def get_actions_by_type(self, action_type: str, days: int = 7) -> List[Dict]:
        """Get all actions of a specific type from the last N days."""
        cutoff = datetime.now() - timedelta(days=days)
        actions = []

        # Scan log files for the date range
        current = cutoff
        while current <= datetime.now():
            date_str = current.strftime('%Y-%m-%d')
            log_file = self.audit_dir / f'audit_{date_str}.json'

            if log_file.exists():
                entries = self._load_log(log_file)
                for entry in entries:
                    if entry['action_type'] == action_type:
                        actions.append(entry)

            current += timedelta(days=1)

        return actions

    def get_daily_summary(self, date: Optional[str] = None) -> Dict:
        """
        Get summary of actions for a specific date.

        Args:
            date: Date string (YYYY-MM-DD), defaults to today

        Returns:
            Summary dict with counts and metrics
        """
        if date is None:
            date = self.current_date

        log_file = self.audit_dir / f'audit_{date}.json'
        entries = self._load_log(log_file)

        summary = {
            'date': date,
            'total_actions': len(entries),
            'by_type': {},
            'by_result': {},
            'by_actor': {},
            'errors': 0,
            'success_rate': 0.0
        }

        for entry in entries:
            # Count by type
            action_type = entry['action_type']
            summary['by_type'][action_type] = summary['by_type'].get(action_type, 0) + 1

            # Count by result
            result = entry['result']
            summary['by_result'][result] = summary['by_result'].get(result, 0) + 1

            # Count by actor
            actor = entry['actor']
            summary['by_actor'][actor] = summary['by_actor'].get(actor, 0) + 1

            # Count errors
            if result == 'failed':
                summary['errors'] += 1

        # Calculate success rate
        if summary['total_actions'] > 0:
            summary['success_rate'] = (
                (summary['total_actions'] - summary['errors']) / summary['total_actions']
            ) * 100

        return summary

    def get_error_report(self, days: int = 7) -> List[Dict]:
        """Get error report for the last N days."""
        cutoff = datetime.now() - timedelta(days=days)
        errors = []

        current = cutoff
        while current <= datetime.now():
            date_str = current.strftime('%Y-%m-%d')
            log_file = self.errors_dir / f'errors_{date_str}.json'

            if log_file.exists():
                entries = self._load_log(log_file)
                errors.extend(entries)

            current += timedelta(days=1)

        return errors

    def get_metrics(self) -> Dict:
        """Get current metrics."""
        return json.loads(self.metrics_file.read_text(encoding='utf-8'))

    def export_audit_log(self, output_path: str, start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> str:
        """
        Export audit log to a file.

        Args:
            output_path: Path to output file
            start_date: Start date (YYYY-MM-DD), optional
            end_date: End date (YYYY-MM-DD), optional

        Returns:
            Path to exported file
        """
        all_entries = []

        # Determine date range
        if start_date is None:
            start_date = '2020-01-01'
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')

        # Collect entries in date range
        current = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')

        while current <= end:
            date_str = current.strftime('%Y-%m-%d')
            log_file = self.audit_dir / f'audit_{date_str}.json'

            if log_file.exists():
                entries = self._load_log(log_file)
                all_entries.extend(entries)

            current += timedelta(days=1)

        # Write to output file
        output = Path(output_path)
        output.write_text(json.dumps(all_entries, indent=2, ensure_ascii=False), encoding='utf-8')

        return str(output)

    def cleanup_old_logs(self, days_to_keep: int = 90):
        """
        Clean up log files older than specified days.

        Args:
            days_to_keep: Number of days to retain logs
        """
        cutoff = datetime.now() - timedelta(days=days_to_keep)

        for log_file in self.audit_dir.glob('audit_*.json'):
            try:
                # Extract date from filename
                date_str = log_file.stem.replace('audit_', '')
                file_date = datetime.strptime(date_str, '%Y-%m-%d')

                if file_date < cutoff:
                    log_file.unlink()
                    print(f'Deleted old log: {log_file.name}')
            except Exception as e:
                print(f'Error processing {log_file.name}: {e}')

        for log_file in self.errors_dir.glob('errors_*.json'):
            try:
                date_str = log_file.stem.replace('errors_', '')
                file_date = datetime.strptime(date_str, '%Y-%m-%d')

                if file_date < cutoff:
                    log_file.unlink()
                    print(f'Deleted old error log: {log_file.name}')
            except Exception as e:
                print(f'Error processing {log_file.name}: {e}')


# Convenience functions for direct usage
_default_logger: Optional[AuditLogger] = None


def get_logger(vault_path: Optional[str] = None) -> AuditLogger:
    """Get or create the default audit logger."""
    global _default_logger

    if _default_logger is None:
        if vault_path is None:
            vault_path = Path(__file__).parent
        _default_logger = AuditLogger(vault_path)

    return _default_logger


def log_action(action_type: str, actor: str, target: str, **kwargs) -> str:
    """Log an action using the default logger."""
    logger = get_logger()
    return logger.log_action(action_type, actor, target, **kwargs)


if __name__ == '__main__':
    # Test the audit logger
    vault_path = Path(__file__).parent

    logger = AuditLogger(vault_path)

    # Test logging
    action_id = logger.log_action(
        action_type='test_action',
        actor='test_user',
        target='test_target',
        parameters={'test': 'data'},
        result='success',
        duration_ms=150
    )

    print(f'Logged action with ID: {action_id}')

    # Get summary
    summary = logger.get_daily_summary()
    print(f"\nToday's Summary:")
    print(json.dumps(summary, indent=2))

    # Get metrics
    metrics = logger.get_metrics()
    print(f"\nMetrics:")
    print(json.dumps(metrics, indent=2))
