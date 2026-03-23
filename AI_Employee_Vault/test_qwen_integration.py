#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify Qwen Code integration with the vault.

This script:
1. Creates a test file in Inbox
2. Runs the watcher briefly to process it
3. Verifies the action file was created
4. Provides Qwen Code commands to process it

Usage:
    python test_qwen_integration.py /path/to/AI_Employee_Vault
"""

import sys
import time
import subprocess
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_qwen_integration.py <vault_path>")
        sys.exit(1)

    vault_path = Path(sys.argv[1]).resolve()
    inbox = vault_path / "Inbox"
    needs_action = vault_path / "Needs_Action"

    # Ensure folders exist
    inbox.mkdir(parents=True, exist_ok=True)
    needs_action.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Qwen Code Vault Integration Test")
    print("=" * 60)

    # Step 1: Create test file
    test_file = inbox / "test_task.txt"
    test_content = """Test Task for AI Employee

Please review this task and create a plan to complete it.
Priority: High
Deadline: End of day

Notes: This is a test task to verify the system is working.
"""
    test_file.write_text(test_content)
    print(f"\n✓ Created test file: {test_file}")

    # Step 2: Run watcher briefly
    print("\n→ Running File System Watcher (one iteration)...")
    watchers_dir = vault_path / "watchers"

    # Run watcher script once using subprocess
    try:
        result = subprocess.run(
            [sys.executable, str(watchers_dir / "filesystem_watcher.py"), str(vault_path), "--interval", "1"],
            capture_output=True,
            text=True,
            timeout=5
        )
    except subprocess.TimeoutExpired:
        pass  # Expected - watcher runs continuously

    # Step 3: Check if action file was created
    action_files = list(needs_action.glob("FILE_*.md"))

    if action_files:
        print(f"\n✓ Action file created: {action_files[0].name}")

        # Read and display the action file
        content = action_files[0].read_text()
        print("\n" + "=" * 60)
        print("Action File Content:")
        print("=" * 60)
        print(content[:500] + "..." if len(content) > 500 else content)

        # Step 4: Provide Qwen Code commands
        print("\n" + "=" * 60)
        print("Next Steps - Process with Qwen Code:")
        print("=" * 60)
        print(f"""
1. Navigate to vault:
   cd "{vault_path}"

2. Start Qwen Code:
   qwen

3. Use this prompt to process the task:
   ---
   Check the /Needs_Action folder and read the pending action file.
   Create a plan in /Plans/ for completing this task.
   After creating the plan, move the action file to /Done/.
   Update Dashboard.md with the activity.
   ---

4. To verify completion:
   - Check /Plans/ for the created plan
   - Check /Done/ for moved files
   - Review Dashboard.md for updates
""")

        print("\n✓ Test completed successfully!")
        print("=" * 60)

    else:
        print("\n✗ No action file created. Check watcher logs for errors.")
        sys.exit(1)


if __name__ == "__main__":
    main()
