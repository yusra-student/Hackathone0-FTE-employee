#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Error Recovery Handler - Gold Tier Feature

Provides graceful error handling and recovery for AI Employee:
- Automatic retries with exponential backoff
- Error categorization and routing
- Circuit breaker pattern
- Graceful degradation
- Error notifications

Usage:
    from error_recovery import ErrorRecovery, RetryableError
    
    recovery = ErrorRecovery(vault_path)
    
    @recovery.retry(max_attempts=3, backoff_seconds=2)
    def my_function():
        # Your code here
        pass
"""

import os
import sys
import time
import json
import traceback
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Callable, List
from functools import wraps
from dotenv import load_dotenv

load_dotenv()


class RetryableError(Exception):
    """Error that should be retried."""
    pass


class NonRetryableError(Exception):
    """Error that should not be retried."""
    pass


class CircuitBreakerOpen(Exception):
    """Circuit breaker is open - service unavailable."""
    pass


class ErrorRecovery:
    """Error recovery and graceful degradation handler."""

    def __init__(self, vault_path: str):
        """
        Initialize error recovery handler.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path).resolve()
        self.logs_dir = self.vault_path / 'Logs'
        self.errors_dir = self.logs_dir / 'Errors'
        self.recovery_dir = self.logs_dir / 'Recovery'

        # Ensure directories exist
        for directory in [self.logs_dir, self.errors_dir, self.recovery_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Circuit breaker state
        self.circuit_breakers: Dict[str, Dict] = {}

        # Error statistics
        self.error_stats_file = self.errors_dir / 'error_stats.json'
        self._init_error_stats()

        # Configuration
        self.max_retries = int(os.getenv('MAX_RETRIES', '3'))
        self.base_backoff = int(os.getenv('BASE_BACKOFF_SECONDS', '2'))
        self.max_backoff = int(os.getenv('MAX_BACKOFF_SECONDS', '60'))
        self.circuit_breaker_threshold = int(os.getenv('CIRCUIT_BREAKER_THRESHOLD', '5'))
        self.circuit_breaker_timeout = int(os.getenv('CIRCUIT_BREAKER_TIMEOUT', '300'))

        # Log file
        self.log_file = self.recovery_dir / f'recovery_{datetime.now().strftime("%Y%m%d")}.log'

    def _init_error_stats(self):
        """Initialize error statistics file."""
        if not self.error_stats_file.exists():
            initial_stats = {
                'total_errors': 0,
                'errors_by_type': {},
                'errors_by_service': {},
                'recovered_count': 0,
                'unrecoverable_count': 0,
                'last_updated': datetime.now().isoformat()
            }
            self.error_stats_file.write_text(json.dumps(initial_stats, indent=2), encoding='utf-8')

    def log(self, message: str, level: str = 'info'):
        """Log a message."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] [{level.upper()}] {message}'
        print(log_message)

        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

    def retry(self, max_attempts: Optional[int] = None,
              backoff_seconds: Optional[int] = None,
              exceptions: Optional[tuple] = None):
        """
        Decorator for retrying a function with exponential backoff.

        Args:
            max_attempts: Maximum retry attempts (default: self.max_retries)
            backoff_seconds: Initial backoff in seconds (default: self.base_backoff)
            exceptions: Tuple of exceptions to catch (default: Exception)

        Returns:
            Decorated function
        """
        if exceptions is None:
            exceptions = (Exception,)

        max_attempts = max_attempts or self.max_retries
        backoff_seconds = backoff_seconds or self.base_backoff

        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                return self._execute_with_retry(
                    func, args, kwargs,
                    max_attempts=max_attempts,
                    backoff_seconds=backoff_seconds,
                    retryable_exceptions=exceptions
                )
            return wrapper
        return decorator

    def _execute_with_retry(self, func: Callable, args: tuple, kwargs: dict,
                            max_attempts: int, backoff_seconds: int,
                            retryable_exceptions: tuple) -> Any:
        """Execute a function with retry logic."""
        func_name = func.__name__
        last_error = None

        for attempt in range(1, max_attempts + 1):
            try:
                self.log(f'Executing {func_name} (attempt {attempt}/{max_attempts})')
                result = func(*args, **kwargs)
                self.log(f'{func_name} succeeded on attempt {attempt}')
                return result

            except retryable_exceptions as e:
                last_error = e
                self.log(f'{func_name} failed (attempt {attempt}): {str(e)}', level='warning')

                # Log error
                self._log_error(func_name, e, attempt, max_attempts)

                # Don't sleep on last attempt
                if attempt < max_attempts:
                    # Exponential backoff with jitter
                    import random
                    backoff = min(backoff_seconds * (2 ** (attempt - 1)), self.max_backoff)
                    jitter = random.uniform(0, backoff * 0.1)
                    sleep_time = backoff + jitter

                    self.log(f'Retrying {func_name} in {sleep_time:.2f} seconds...')
                    time.sleep(sleep_time)

            except Exception as e:
                # Non-retryable error
                self.log(f'{func_name} encountered non-retryable error: {str(e)}', level='error')
                self._log_error(func_name, e, attempt, max_attempts, retryable=False)
                raise

        # All retries exhausted
        error_msg = f'{func_name} failed after {max_attempts} attempts: {str(last_error)}'
        self.log(error_msg, level='error')
        raise NonRetryableError(error_msg) from last_error

    def _log_error(self, func_name: str, error: Exception, attempt: int,
                   max_attempts: int, retryable: bool = True):
        """Log error to file and update statistics."""
        error_entry = {
            'timestamp': datetime.now().isoformat(),
            'function': func_name,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'attempt': attempt,
            'max_attempts': max_attempts,
            'retryable': retryable,
            'stack_trace': traceback.format_exc()
        }

        # Save to error log
        error_file = self.errors_dir / f'errors_{datetime.now().strftime("%Y%m%d")}.json'
        errors = self._load_json(error_file, [])
        errors.append(error_entry)
        self._save_json(error_file, errors)

        # Update statistics
        self._update_error_stats(type(error).__name__, func_name, retryable)

    def _update_error_stats(self, error_type: str, service: str, retryable: bool):
        """Update error statistics."""
        stats = self._load_json(self.error_stats_file, {})

        stats['total_errors'] = stats.get('total_errors', 0) + 1
        stats['last_updated'] = datetime.now().isoformat()

        # By type
        if error_type not in stats.get('errors_by_type', {}):
            stats['errors_by_type'] = stats.get('errors_by_type', {})
            stats['errors_by_type'][error_type] = 0
        stats['errors_by_type'][error_type] += 1

        # By service
        if service not in stats.get('errors_by_service', {}):
            stats['errors_by_service'] = stats.get('errors_by_service', {})
            stats['errors_by_service'][service] = 0
        stats['errors_by_service'][service] += 1

        # Recovered vs unrecoverable
        if retryable:
            stats['recovered_count'] = stats.get('recovered_count', 0) + 1
        else:
            stats['unrecoverable_count'] = stats.get('unrecoverable_count', 0) + 1

        self._save_json(self.error_stats_file, stats)

    def _load_json(self, filepath: Path, default: Any) -> Any:
        """Load JSON from file."""
        try:
            if filepath.exists():
                content = filepath.read_text(encoding='utf-8')
                return json.loads(content) if content else default
        except:
            pass
        return default

    def _save_json(self, filepath: Path, data: Any):
        """Save JSON to file."""
        filepath.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')

    # Circuit Breaker Pattern

    def circuit_breaker(self, service_name: str, failure_threshold: Optional[int] = None,
                        recovery_timeout: Optional[int] = None):
        """
        Decorator implementing circuit breaker pattern.

        Args:
            service_name: Name of the service (for tracking)
            failure_threshold: Failures before opening circuit
            recovery_timeout: Seconds before attempting recovery

        Returns:
            Decorated function
        """
        failure_threshold = failure_threshold or self.circuit_breaker_threshold
        recovery_timeout = recovery_timeout or self.circuit_breaker_timeout

        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                return self._execute_with_circuit_breaker(
                    func, args, kwargs,
                    service_name=service_name,
                    failure_threshold=failure_threshold,
                    recovery_timeout=recovery_timeout
                )
            return wrapper
        return decorator

    def _execute_with_circuit_breaker(self, func: Callable, args: tuple, kwargs: dict,
                                       service_name: str, failure_threshold: int,
                                       recovery_timeout: int) -> Any:
        """Execute function with circuit breaker protection."""
        # Initialize circuit breaker if needed
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = {
                'state': 'closed',
                'failure_count': 0,
                'last_failure': None,
                'last_success': None
            }

        cb = self.circuit_breakers[service_name]

        # Check if circuit is open
        if cb['state'] == 'open':
            # Check if recovery timeout has passed
            if cb['last_failure']:
                last_failure_time = datetime.fromisoformat(cb['last_failure'])
                elapsed = (datetime.now() - last_failure_time).total_seconds()

                if elapsed >= recovery_timeout:
                    # Try half-open
                    cb['state'] = 'half-open'
                    self.log(f'Circuit breaker for {service_name} entering half-open state')
                else:
                    raise CircuitBreakerOpen(
                        f'Circuit breaker open for {service_name}. '
                        f'Try again in {recovery_timeout - elapsed:.0f} seconds'
                    )

        try:
            result = func(*args, **kwargs)

            # Success
            if cb['state'] == 'half-open':
                cb['state'] = 'closed'
                cb['failure_count'] = 0
                self.log(f'Circuit breaker for {service_name} closed (recovered)')

            cb['last_success'] = datetime.now().isoformat()
            return result

        except Exception as e:
            # Failure
            cb['failure_count'] = cb.get('failure_count', 0) + 1
            cb['last_failure'] = datetime.now().isoformat()

            if cb['failure_count'] >= failure_threshold:
                cb['state'] = 'open'
                self.log(f'Circuit breaker for {service_name} opened after {cb["failure_count"]} failures',
                        level='warning')

            raise

    # Graceful Degradation

    def graceful_degradation(self, fallback: Any = None,
                             fallback_function: Optional[Callable] = None):
        """
        Decorator for graceful degradation on failure.

        Args:
            fallback: Fallback value to return on failure
            fallback_function: Fallback function to call on failure

        Returns:
            Decorated function
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    self.log(f'{func.__name__} failed, using fallback: {str(e)}', level='warning')

                    if fallback_function:
                        try:
                            return fallback_function(*args, **kwargs)
                        except Exception as fallback_error:
                            self.log(f'Fallback function also failed: {str(fallback_error)}', level='error')

                    return fallback
            return wrapper
        return decorator

    # Error Notifications

    def notify_critical_error(self, error_type: str, message: str,
                               context: Optional[Dict] = None):
        """
        Notify about a critical error.

        Args:
            error_type: Type of error
            message: Error message
            context: Additional context
        """
        notification = {
            'timestamp': datetime.now().isoformat(),
            'level': 'critical',
            'error_type': error_type,
            'message': message,
            'context': context or {}
        }

        # Save to notifications file
        notifications_file = self.errors_dir / 'critical_notifications.json'
        notifications = self._load_json(notifications_file, [])
        notifications.append(notification)
        self._save_json(notifications_file, notifications)

        # Log
        self.log(f'CRITICAL ERROR: {error_type} - {message}', level='error')

        # Could also send email/SMS notification here
        # self._send_email_notification(notification)
        # self._send_sms_notification(notification)

    def get_error_summary(self, days: int = 7) -> Dict:
        """
        Get error summary for the last N days.

        Args:
            days: Number of days to summarize

        Returns:
            Summary dict
        """
        stats = self._load_json(self.error_stats_file, {})

        # Collect errors from log files
        all_errors = []
        cutoff = datetime.now() - timedelta(days=days)

        current = cutoff
        while current <= datetime.now():
            date_str = current.strftime('%Y-%m-%d')
            error_file = self.errors_dir / f'errors_{date_str}.json'

            if error_file.exists():
                errors = self._load_json(error_file, [])
                all_errors.extend(errors)

            current += timedelta(days=1)

        summary = {
            'period_days': days,
            'total_errors': len(all_errors),
            'by_type': stats.get('errors_by_type', {}),
            'by_service': stats.get('errors_by_service', {}),
            'recovered': stats.get('recovered_count', 0),
            'unrecoverable': stats.get('unrecoverable_count', 0),
            'circuit_breakers_open': sum(
                1 for cb in self.circuit_breakers.values() if cb['state'] == 'open'
            )
        }

        return summary

    def reset_circuit_breaker(self, service_name: str):
        """Reset circuit breaker for a service."""
        if service_name in self.circuit_breakers:
            self.circuit_breakers[service_name] = {
                'state': 'closed',
                'failure_count': 0,
                'last_failure': None,
                'last_success': None
            }
            self.log(f'Circuit breaker reset for {service_name}')

    def clear_old_errors(self, days_to_keep: int = 30):
        """Clear error logs older than specified days."""
        cutoff = datetime.now() - timedelta(days=days_to_keep)

        for error_file in self.errors_dir.glob('errors_*.json'):
            try:
                date_str = error_file.stem.replace('errors_', '')
                file_date = datetime.strptime(date_str, '%Y-%m-%d')

                if file_date < cutoff:
                    error_file.unlink()
                    self.log(f'Deleted old error log: {error_file.name}')
            except Exception as e:
                self.log(f'Error processing {error_file.name}: {e}')


# Global error recovery instance
_error_recovery: Optional[ErrorRecovery] = None


def get_error_recovery(vault_path: Optional[str] = None) -> ErrorRecovery:
    """Get or create the error recovery handler."""
    global _error_recovery

    if _error_recovery is None:
        if vault_path is None:
            vault_path = Path(__file__).parent
        _error_recovery = ErrorRecovery(vault_path)

    return _error_recovery


if __name__ == '__main__':
    # Test the error recovery system
    vault_path = Path(__file__).parent

    recovery = ErrorRecovery(vault_path)

    # Test retry decorator
    @recovery.retry(max_attempts=3, backoff_seconds=1)
    def flaky_function():
        import random
        if random.random() < 0.7:
            raise RetryableError('Random failure')
        return 'Success!'

    # Test circuit breaker
    @recovery.circuit_breaker('test_service', failure_threshold=3)
    def service_call():
        return 'Service response'

    # Test graceful degradation
    @recovery.graceful_degradation(fallback='Fallback value')
    def unreliable_function():
        raise Exception('Always fails')

    print('Testing error recovery...')

    # Test retry
    try:
        result = flaky_function()
        print(f'Flaky function result: {result}')
    except NonRetryableError as e:
        print(f'Flaky function failed: {e}')

    # Test circuit breaker
    try:
        result = service_call()
        print(f'Service call result: {result}')
    except CircuitBreakerOpen as e:
        print(f'Circuit breaker open: {e}')

    # Test graceful degradation
    result = unreliable_function()
    print(f'Unreliable function result: {result}')

    # Get error summary
    summary = recovery.get_error_summary()
    print(f'\nError Summary: {json.dumps(summary, indent=2)}')
