#!/usr/bin/env python3
"""
Ralph Wiggum - Persistence loop for AI Employee
Intercepts Claude's exit and re-injects prompts until tasks are complete.

Based on: https://github.com/anthropics/claude-code/tree/main/.claude/plugins/ralph-wiggum
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from datetime import datetime

# Get vault root (4 levels up: scripts -> ralph-wiggum -> skills -> .qwen -> vault)
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
VAULT_ROOT = Path(SCRIPT_DIR).parents[3]

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('ralph-wiggum')

# Paths
STATE_DIR = VAULT_ROOT / ".qwen" / "ralph_state"
TASKS_DIR = VAULT_ROOT / "Tasks"
DONE_DIR = VAULT_ROOT / "Done"
MAX_ITERATIONS_DEFAULT = 10

STATE_DIR.mkdir(parents=True, exist_ok=True)
TASKS_DIR.mkdir(parents=True, exist_ok=True)


class RalphWiggumState:
    """Manages state for the Ralph Wiggum persistence loop."""

    def __init__(self, task_id: str):
        self.task_id = task_id
        self.state_file = STATE_DIR / f"{task_id}.json"
        self.state = self.load()

    def load(self) -> dict:
        """Load state from file."""
        if self.state_file.exists():
            with open(self.state_file, 'r') as f:
                return json.load(f)
        return {
            'task_id': self.task_id,
            'prompt': '',
            'iteration': 0,
            'max_iterations': MAX_ITERATIONS_DEFAULT,
            'started': None,
            'last_output': '',
            'completion_promise': None,
            'status': 'pending',
            'completed': False
        }

    def save(self):
        """Save state to file."""
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)

    def start(self, prompt: str, completion_promise: str = None,
              max_iterations: int = MAX_ITERATIONS_DEFAULT):
        """Start a new task."""
        self.state.update({
            'prompt': prompt,
            'completion_promise': completion_promise,
            'max_iterations': max_iterations,
            'started': datetime.now().isoformat(),
            'iteration': 0,
            'status': 'running',
            'completed': False
        })
        self.save()

        # Create task file
        task_file = TASKS_DIR / f"{self.task_id}.md"
        task_file.write_text(f'''---
type: task
id: {self.task_id}
prompt: {prompt[:100]}...
started: {self.state['started']}
max_iterations: {max_iterations}
status: running
---

# Task: {self.task_id}

## Prompt
{prompt}

## Completion Criteria
{"Look for: " + completion_promise if completion_promise else "Move task file to /Done folder"}

## Iterations
0 / {max_iterations}
''', encoding='utf-8')

    def increment_iteration(self, output: str = ''):
        """Increment iteration counter and save output."""
        self.state['iteration'] += 1
        self.state['last_output'] = output[:1000]  # Last 1000 chars
        self.state['last_check'] = datetime.now().isoformat()

        # Update task file
        task_file = TASKS_DIR / f"{self.task_id}.md"
        if task_file.exists():
            content = task_file.read_text(encoding='utf-8')
            # Update iteration count
            content = content.replace(
                f"## Iterations\n{self.state['iteration'] - 1} / {self.state['max_iterations']}",
                f"## Iterations\n{self.state['iteration']} / {self.state['max_iterations']}"
            )
            task_file.write_text(content, encoding='utf-8')

        self.save()

    def check_completion(self) -> bool:
        """Check if task is complete."""
        # Check iteration limit
        if self.state['iteration'] >= self.state['max_iterations']:
            logger.info(f"Max iterations ({self.state['max_iterations']}) reached")
            return True

        # Check completion promise in output
        if self.state['completion_promise']:
            if self.state['completion_promise'] in self.state['last_output']:
                logger.info("Completion promise detected in output")
                return True

        # Check if task file moved to Done
        task_file = TASKS_DIR / f"{self.task_id}.md"
        done_file = DONE_DIR / f"{self.task_id}.md"

        if not task_file.exists() and done_file.exists():
            logger.info("Task file moved to Done folder")
            return True

        return False

    def complete(self, success: bool = True):
        """Mark task as complete."""
        self.state['completed'] = True
        self.state['status'] = 'completed' if success else 'failed'
        self.state['completed_at'] = datetime.now().isoformat()
        self.save()

        # Move task file to Done
        task_file = TASKS_DIR / f"{self.task_id}.md"
        done_file = DONE_DIR / f"{self.task_id}.md"

        if task_file.exists():
            content = task_file.read_text(encoding='utf-8')
            content += f"\n\n---\n*Completed: {datetime.now().isoformat()}*\n"
            done_file.write_text(content, encoding='utf-8')
            task_file.unlink()

    def should_continue(self) -> bool:
        """Check if we should continue the loop."""
        if self.state['completed']:
            return False
        if self.state['iteration'] >= self.state['max_iterations']:
            return False
        return True

    def get_reinject_prompt(self) -> str:
        """Get the prompt to re-inject."""
        return self.state['prompt']


class RalphWiggumPlugin:
    """Ralph Wiggum plugin for Claude Code persistence."""

    def __init__(self, vault_path: str = str(VAULT_ROOT)):
        self.vault_path = Path(vault_path)
        self.current_state = None

    def start_task(self, prompt: str, completion_promise: str = None,
                   max_iterations: int = MAX_ITERATIONS_DEFAULT) -> RalphWiggumState:
        """Start a new Ralph Wiggum task."""
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        state = RalphWiggumState(task_id)
        state.start(prompt, completion_promise, max_iterations)
        self.current_state = state
        logger.info(f"Started task: {task_id}")
        return state

    def check_exit(self, output: str) -> bool:
        """
        Check if Claude is trying to exit.
        Returns True if we should block exit and continue.
        """
        if not self.current_state:
            return False

        # Save output
        self.current_state.increment_iteration(output)

        # Check completion
        if self.current_state.check_completion():
            self.current_state.complete(success=True)
            logger.info("Task complete, allowing exit")
            return False

        # Check max iterations
        if self.current_state.state['iteration'] >= self.current_state.state['max_iterations']:
            self.current_state.complete(success=False)
            logger.warning("Max iterations reached, task incomplete")
            return False

        # Block exit - task not complete
        logger.info(f"Iteration {self.current_state.state['iteration']}, continuing...")
        return True

    def get_status(self) -> dict:
        """Get status of all Ralph Wiggum tasks."""
        tasks = []
        for state_file in STATE_DIR.glob("*.json"):
            with open(state_file, 'r') as f:
                state = json.load(f)
                tasks.append(state)

        return {
            'active': len([t for t in tasks if not t.get('completed', False)]),
            'completed': len([t for t in tasks if t.get('completed', False)]),
            'tasks': tasks
        }


def ralph_loop(prompt: str, completion_promise: str = None,
               max_iterations: int = MAX_ITERATIONS_DEFAULT):
    """
    Run a Ralph Wiggum loop.

    This is a helper function that:
    1. Creates a task state
    2. Outputs the initial prompt
    3. Waits for Claude to process
    4. Checks for completion
    5. Re-injects prompt if not complete
    """
    plugin = RalphWiggumPlugin()
    state = plugin.start_task(prompt, completion_promise, max_iterations)

    print(f"\n{'='*60}")
    print(f"RALPH WIGGUM LOOP STARTED")
    print(f"{'='*60}")
    print(f"Task ID: {state.task_id}")
    print(f"Prompt: {prompt[:100]}...")
    print(f"Max Iterations: {max_iterations}")
    print(f"Completion: {completion_promise or 'Move task to /Done'}")
    print(f"{'='*60}\n")

    # Output the initial prompt for Claude
    print(f"\n>>> INITIAL PROMPT:")
    print(prompt)
    print("\n>>> Working... (Ralph Wiggum will re-inject if incomplete)\n")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Ralph Wiggum - Persistence Loop for AI Employee',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Start a Ralph loop with completion promise
  python ralph_wiggum.py start "Process all files in /Needs_Action" --promise "TASK_COMPLETE"

  # Start with file-based completion
  python ralph_wiggum.py start "Review and categorize documents" --max-iterations 5

  # Check status
  python ralph_wiggum.py status

  # Check if exit should be blocked (for integration)
  python ralph_wiggum.py check-exit --task-id task_20260107_103000
        '''
    )

    parser.add_argument('command', choices=['start', 'status', 'check-exit', 'list'],
                        help='Command to run')
    parser.add_argument('prompt', nargs='?', default='',
                        help='Task prompt')
    parser.add_argument('--promise', type=str, dest='promise',
                        help='Completion promise string to look for')
    parser.add_argument('--max-iterations', type=int, default=MAX_ITERATIONS_DEFAULT,
                        help='Maximum iterations before stopping')
    parser.add_argument('--task-id', type=str,
                        help='Task ID for check-exit command')
    parser.add_argument('--output', type=str,
                        help='Previous output to check (for check-exit)')

    args = parser.parse_args()

    plugin = RalphWiggumPlugin()

    if args.command == 'start':
        if not args.prompt:
            print("Error: prompt required for start command")
            sys.exit(1)
        ralph_loop(args.prompt, args.promise, args.max_iterations)

    elif args.command == 'status':
        status = plugin.get_status()
        print(f"=== Ralph Wiggum Status ===")
        print(f"Active: {status['active']}")
        print(f"Completed: {status['completed']}")
        if status['tasks']:
            print("\nTasks:")
            for task in status['tasks'][-5:]:  # Last 5 tasks
                status_icon = "✓" if task.get('completed') else "○"
                print(f"  {status_icon} {task['task_id']}: {task['status']} (iter {task['iteration']}/{task['max_iterations']})")

    elif args.command == 'check-exit':
        if not args.task_id:
            print("Error: --task-id required")
            sys.exit(1)

        state = RalphWiggumState(args.task_id)
        if args.output:
            state.state['last_output'] = args.output

        should_block = plugin.check_exit(args.output or '')

        if should_block:
            print("BLOCK_EXIT")
            print(f"\nTask {args.task_id} is not complete.")
            print(f"Iteration: {state.state['iteration']}/{state.state['max_iterations']}")
            print("\nRe-injecting prompt...")
            print(state.get_reinject_prompt())
        else:
            print("ALLOW_EXIT")
            print("Task is complete or max iterations reached.")

    elif args.command == 'list':
        status = plugin.get_status()
        for task in status['tasks']:
            print(f"{task['task_id']}\t{task['status']}\t{task['iteration']}/{task['max_iterations']}")


if __name__ == '__main__':
    main()
