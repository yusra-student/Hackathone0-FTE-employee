#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ralph Wiggum Loop - Gold Tier Feature

Implements the Ralph Wiggum pattern for autonomous multi-step task completion.
This Stop hook pattern keeps Qwen Code iterating until tasks are complete.

Architecture:
1. Orchestrator creates state file with task prompt
2. Qwen Code works on task
3. Qwen tries to exit
4. Stop hook checks: Is task complete?
5. YES → Allow exit
6. NO → Block exit, re-inject prompt (loop continues)

Usage:
    python ralph_loop.py /path/to/vault "Process all files in Needs_Action"
    
Or use the Qwen Code plugin:
    /ralph-loop "Your task description" --max-iterations 10
"""

import os
import sys
import json
import time
import signal
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv

load_dotenv()


class RalphLoopState:
    """Manages state for a Ralph Wiggum loop iteration."""

    def __init__(self, vault_path: Path, task_id: str):
        self.vault_path = vault_path
        self.task_id = task_id
        self.state_file = vault_path / 'Plans' / f'ralph_state_{task_id}.json'
        self.prompt_file = vault_path / 'Plans' / f'ralph_prompt_{task_id}.md'
        self.output_file = vault_path / 'Plans' / f'ralph_output_{task_id}.md'
        self.log_file = vault_path / 'Logs' / f'ralph_{task_id}.log'

        self.state = self._load_state()

    def _load_state(self) -> Dict:
        """Load state from file."""
        if self.state_file.exists():
            try:
                content = self.state_file.read_text(encoding='utf-8')
                return json.loads(content)
            except:
                pass

        return {
            'task_id': self.task_id,
            'created_at': datetime.now().isoformat(),
            'status': 'pending',
            'iteration': 0,
            'max_iterations': 10,
            'prompt': '',
            'last_output': '',
            'completion_detected': False,
            'completion_promise': 'TASK_COMPLETE',
            'errors': []
        }

    def save_state(self):
        """Save state to file."""
        self.state['last_updated'] = datetime.now().isoformat()
        self.state_file.write_text(json.dumps(self.state, indent=2, ensure_ascii=False), encoding='utf-8')

    def log(self, message: str):
        """Log a message."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] {message}'

        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

        print(log_message)

    def increment_iteration(self):
        """Increment iteration counter."""
        self.state['iteration'] += 1
        self.save_state()

    def set_output(self, output: str):
        """Set the last output from Qwen."""
        self.state['last_output'] = output
        self.save_state()

    def check_completion(self) -> bool:
        """Check if task is complete."""
        # Check for completion promise in output
        if self.state.get('completion_promise'):
            promise = self.state['completion_promise']
            if f'<promise>{promise}</promise>' in self.state.get('last_output', ''):
                self.state['completion_detected'] = True
                self.state['status'] = 'completed'
                self.save_state()
                return True

        # Check if task files moved to Done
        needs_action_dir = self.vault_path / 'Needs_Action'
        if needs_action_dir.exists():
            pending_files = list(needs_action_dir.glob('*.md'))
            if len(pending_files) == 0:
                self.state['completion_detected'] = True
                self.state['status'] = 'completed'
                self.save_state()
                return True

        return False

    def should_continue(self) -> bool:
        """Check if loop should continue."""
        if self.state['completion_detected']:
            return False

        if self.state['iteration'] >= self.state['max_iterations']:
            self.state['status'] = 'max_iterations_reached'
            self.save_state()
            return False

        return True


class RalphWiggumLoop:
    """Ralph Wiggum Loop manager for autonomous task completion."""

    def __init__(self, vault_path: str):
        """
        Initialize the Ralph Wiggum Loop.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path).resolve()
        self.plans_dir = self.vault_path / 'Plans'
        self.logs_dir = self.vault_path / 'Logs'
        self.in_progress_dir = self.vault_path / 'In_Progress' / 'ralph_wiggum'

        # Ensure directories exist
        for directory in [self.plans_dir, self.logs_dir, self.in_progress_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Active loops
        self.active_loops: Dict[str, RalphLoopState] = {}

        # Configuration
        self.default_max_iterations = int(os.getenv('RALPH_MAX_ITERATIONS', '10'))
        self.iteration_delay = int(os.getenv('RALPH_ITERATION_DELAY', '2'))

    def start_loop(self, task_description: str,
                   max_iterations: Optional[int] = None,
                   completion_promise: Optional[str] = None,
                   task_files: Optional[List[str]] = None) -> str:
        """
        Start a new Ralph Wiggum loop.

        Args:
            task_description: Description of the task
            max_iterations: Maximum iterations (default: env or 10)
            completion_promise: Promise string to detect completion
            task_files: Specific files to process

        Returns:
            Task ID for the loop
        """
        # Generate task ID
        task_id = f'task_{datetime.now().strftime("%Y%m%d_%H%M%S")}'

        max_iterations = max_iterations or self.default_max_iterations

        # Create state
        state = RalphLoopState(self.vault_path, task_id)
        state.state['prompt'] = task_description
        state.state['max_iterations'] = max_iterations
        if completion_promise:
            state.state['completion_promise'] = completion_promise
        if task_files:
            state.state['task_files'] = task_files

        state.save_state()
        self.active_loops[task_id] = state

        # Create initial prompt file
        prompt_content = self._create_initial_prompt(task_description, task_files)
        state.prompt_file.write_text(prompt_content, encoding='utf-8')

        # Move task files to In_Progress
        if task_files:
            self._claim_task_files(task_files)

        state.log(f'Ralph Wiggum Loop started: {task_id}')
        state.log(f'Task: {task_description}')
        state.log(f'Max iterations: {max_iterations}')

        return task_id

    def _create_initial_prompt(self, task_description: str,
                                task_files: Optional[List[str]] = None) -> str:
        """Create initial prompt file for Qwen Code."""

        files_context = ''
        if task_files:
            files_context = f'\n\n**Task Files to Process:**\n'
            for f in task_files:
                files_context += f'- {f}\n'

        return f'''---
type: ralph_wiggum_task
created: {datetime.now().isoformat()}
status: in_progress
iteration: 0
---

# Ralph Wiggum Loop Task

**Task ID:** Generated at start
**Started:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Task Description

{task_description}
{files_context}
## Instructions

1. Read and understand the task above
2. Check the relevant folders (/Needs_Action, /Pending_Approval, etc.)
3. Create a plan in /Plans/ if needed
4. Execute the plan step by step
5. When complete, output: `<promise>TASK_COMPLETE</promise>`

## Important

- Do not exit until the task is complete
- If you encounter errors, log them and continue with next step
- Move processed files to /Done when complete
- Update Dashboard.md with summary

## Completion Signal

When you have completed all steps, output exactly:
`<promise>TASK_COMPLETE</promise>`

This tells the system you are done and can exit.

---
*Created by RalphWiggumLoop*
'''

    def _claim_task_files(self, task_files: List[str]):
        """Move task files to In_Progress to claim them."""
        needs_action = self.vault_path / 'Needs_Action'

        for filename in task_files:
            source = needs_action / filename
            if source.exists():
                dest = self.in_progress_dir / filename
                source.rename(dest)

    def run_iteration(self, task_id: str, qwen_output: str) -> bool:
        """
        Run one iteration of the loop.

        Args:
            task_id: Task ID
            qwen_output: Output from Qwen Code

        Returns:
            True if should continue, False if complete
        """
        if task_id not in self.active_loops:
            print(f'Task {task_id} not found')
            return False

        state = self.active_loops[task_id]

        # Save Qwen output
        state.set_output(qwen_output)
        state.increment_iteration()

        # Check completion
        if state.check_completion():
            state.log(f'Task completed after {state.state["iteration"]} iterations')
            self._finalize_task(task_id, success=True)
            return False

        # Check max iterations
        if not state.should_continue():
            state.log(f'Max iterations ({state.state["max_iterations"]}) reached')
            self._finalize_task(task_id, success=False)
            return False

        # Continue loop
        state.log(f'Iteration {state.state["iteration"]} complete, continuing...')

        # Create next prompt (re-inject with context)
        next_prompt = self._create_next_prompt(state)
        state.prompt_file.write_text(next_prompt, encoding='utf-8')

        # Delay before next iteration
        time.sleep(self.iteration_delay)

        return True

    def _create_next_prompt(self, state: RalphLoopState) -> str:
        """Create prompt for next iteration."""
        return f'''---
type: ralph_wiggum_iteration
iteration: {state.state["iteration"]}
---

# Ralph Wiggum Loop - Iteration {state.state["iteration"]}

## Original Task

{state.state["prompt"]}

## Previous Output

{state.state["last_output"][-5000:]}  # Last 5000 chars

## Status

- Iteration: {state.state["iteration"]} / {state.state["max_iterations"]}
- Completion: Not yet detected
- Continue working on the task

## Instructions

Continue from where you left off. Review your previous output and:
1. Check what's already done
2. Identify what still needs to be done
3. Continue executing the task
4. When fully complete, output: `<promise>TASK_COMPLETE</promise>`

---
*Continue working - task not yet complete*
'''

    def _finalize_task(self, task_id: str, success: bool):
        """Finalize a task (success or failure)."""
        if task_id not in self.active_loops:
            return

        state = self.active_loops[task_id]
        state.state['status'] = 'completed' if success else 'failed'
        state.state['completed_at'] = datetime.now().isoformat()
        state.save_state()

        # Move files from In_Progress to Done
        if success:
            for filepath in self.in_progress_dir.glob('*'):
                if filepath.is_file():
                    dest = self.vault_path / 'Done' / filepath.name
                    try:
                        filepath.rename(dest)
                        state.log(f'Moved {filepath.name} to Done')
                    except Exception as e:
                        state.log(f'Error moving {filepath.name}: {e}')

        # Remove from active loops
        del self.active_loops[task_id]

        state.log(f'Task finalized: {"success" if success else "failed"}')

    def get_loop_status(self, task_id: str) -> Optional[Dict]:
        """Get status of a loop."""
        if task_id in self.active_loops:
            return self.active_loops[task_id].state

        # Check state file
        state_file = self.plans_dir / f'ralph_state_{task_id}.json'
        if state_file.exists():
            try:
                content = state_file.read_text(encoding='utf-8')
                return json.loads(content)
            except:
                pass

        return None

    def list_active_loops(self) -> List[Dict]:
        """List all active loops."""
        return [state.state for state in self.active_loops.values()]

    def stop_loop(self, task_id: str):
        """Stop a loop manually."""
        if task_id in self.active_loops:
            state = self.active_loops[task_id]
            state.state['status'] = 'stopped_by_user'
            state.state['stopped_at'] = datetime.now().isoformat()
            state.save_state()

            state.log('Loop stopped by user')

            # Return files to Needs_Action
            for filepath in self.in_progress_dir.glob('*'):
                if filepath.is_file():
                    dest = self.vault_path / 'Needs_Action' / filepath.name
                    try:
                        filepath.rename(dest)
                    except:
                        pass

            del self.active_loops[task_id]


def main():
    """Main entry point for CLI usage."""
    if len(sys.argv) < 3:
        print('Ralph Wiggum Loop - Autonomous Task Completion')
        print('=' * 60)
        print('Usage: python ralph_loop.py <vault_path> <task_description>')
        print('')
        print('Options:')
        print('  --max-iterations N    Maximum iterations (default: 10)')
        print('  --completion-promise  Promise string for completion detection')
        print('  --files FILE1,FILE2   Specific files to process')
        print('')
        print('Example:')
        print('  python ralph_loop.py ./AI_Employee_Vault "Process all emails"')
        print('  python ralph_loop.py ./vault "Generate reports" --max-iterations 5')
        sys.exit(1)

    vault_path = sys.argv[1]
    task_description = sys.argv[2]

    # Parse options
    max_iterations = None
    completion_promise = None
    task_files = None

    if '--max-iterations' in sys.argv:
        try:
            idx = sys.argv.index('--max-iterations')
            max_iterations = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            pass

    if '--completion-promise' in sys.argv:
        try:
            idx = sys.argv.index('--completion-promise')
            completion_promise = sys.argv[idx + 1]
        except IndexError:
            completion_promise = 'TASK_COMPLETE'

    if '--files' in sys.argv:
        try:
            idx = sys.argv.index('--files')
            task_files = sys.argv[idx + 1].split(',')
        except IndexError:
            pass

    if not Path(vault_path).exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    # Create loop manager
    loop_manager = RalphWiggumLoop(vault_path)

    # Start loop
    task_id = loop_manager.start_loop(
        task_description=task_description,
        max_iterations=max_iterations,
        completion_promise=completion_promise,
        task_files=task_files
    )

    print(f'\nRalph Wiggum Loop started!')
    print(f'Task ID: {task_id}')
    print(f'Max iterations: {max_iterations or "default"}')
    print(f'\nTo check status:')
    print(f'  python ralph_loop.py {vault_path} --status {task_id}')
    print(f'\nTo stop:')
    print(f'  python ralph_loop.py {vault_path} --stop {task_id}')


if __name__ == '__main__':
    main()
