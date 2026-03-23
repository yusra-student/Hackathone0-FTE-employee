#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File System Watcher - Monitors a drop folder for new files.

When files are added to the Inbox folder, this watcher:
1. Detects the new file
2. Copies it to Needs_Action folder
3. Creates a metadata .md file with file information

This is the simplest watcher to set up - just drag files into the Inbox folder!

Usage:
    python filesystem_watcher.py /path/to/AI_Employee_Vault

Or run continuously with:
    python filesystem_watcher.py /path/to/AI_Employee_Vault --interval 30
"""

import os
import sys
import shutil
import hashlib
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher


class FileSystemWatcher(BaseWatcher):
    """Watches the Inbox folder for new files."""

    def __init__(self, vault_path: str, check_interval: int = 30):
        """
        Initialize the file system watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            check_interval: Seconds between checks (default: 30)
        """
        # Convert to absolute path
        vault_path = str(Path(vault_path).resolve())

        super().__init__(vault_path, check_interval)

        self.inbox = self.vault_path / 'Inbox'
        self.processed_log = self.vault_path / 'Logs' / 'processed_files.txt'

        # Ensure folders exist
        self.inbox.mkdir(parents=True, exist_ok=True)
        self.processed_log.parent.mkdir(parents=True, exist_ok=True)

        # Load processed files log
        self.processed_files = self._load_processed_log()

    def _load_processed_log(self) -> set:
        """Load the set of already processed files."""
        if self.processed_log.exists():
            with open(self.processed_log, 'r') as f:
                return set(line.strip() for line in f)
        return set()

    def _save_to_log(self, filename: str):
        """Save a filename to the processed log."""
        with open(self.processed_log, 'a') as f:
            f.write(filename + '\n')

    def _get_file_hash(self, filepath: Path) -> str:
        """Get MD5 hash of a file for duplicate detection."""
        hash_md5 = hashlib.md5()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def check_for_updates(self) -> list:
        """
        Check for new files in the Inbox folder.

        Returns:
            List of file paths that need processing
        """
        new_files = []

        if not self.inbox.exists():
            return new_files

        for filepath in self.inbox.iterdir():
            if filepath.is_file():
                # Check if already processed (by filename)
                if filepath.name not in self.processed_files:
                    new_files.append(filepath)

        return new_files

    def create_action_file(self, filepath: Path) -> Path:
        """
        Create an action file for the dropped file.

        Copies the file to Needs_Action and creates a metadata .md file.

        Args:
            filepath: Path to the file in Inbox

        Returns:
            Path to the created metadata file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Generate unique ID
        file_hash = self._get_file_hash(filepath)[:8]
        unique_id = f'{timestamp}_{file_hash}'

        # Copy file to Needs_Action
        dest_path = self.needs_action / f'FILE_{filepath.name}'

        # If destination exists, add unique ID
        if dest_path.exists():
            dest_path = self.needs_action / f'FILE_{unique_id}_{filepath.name}'

        shutil.copy2(filepath, dest_path)

        # Get file size
        file_size = filepath.stat().st_size

        # Create metadata file
        metadata_path = self.needs_action / f'FILE_{unique_id}_{filepath.stem}.md'

        content = f'''---
type: file_drop
original_name: {filepath.name}
size: {file_size}
size_formatted: {self._format_size(file_size)}
received: {datetime.now().isoformat()}
status: pending
source_path: {filepath}
---

# File Dropped for Processing

**Original File:** `{filepath.name}`

**File Size:** {self._format_size(file_size)}

**Received:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Suggested Actions

- [ ] Review file content
- [ ] Determine required action
- [ ] Process and move to /Done when complete

## Notes

<!-- Add your notes here -->

---
*Created by FileSystemWatcher*
'''

        metadata_path.write_text(content)

        # Log as processed
        self._save_to_log(filepath.name)

        # Remove from Inbox after processing (keeps Inbox clean)
        # Comment out this line if you want to keep originals in Inbox
        filepath.unlink()

        return metadata_path

    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f'{size_bytes:.2f} {unit}'
            size_bytes /= 1024.0
        return f'{size_bytes:.2f} TB'


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print('Usage: python filesystem_watcher.py <vault_path> [--interval <seconds>]')
        print('Example: python filesystem_watcher.py ./AI_Employee_Vault --interval 30')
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

    # Create and run watcher
    watcher = FileSystemWatcher(vault_path, interval)
    watcher.run()


if __name__ == '__main__':
    main()
