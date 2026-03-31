# Task Processor Skill

Processes tasks through the workflow: Inbox → Needs_Action → Done

## Commands

- `python scripts/task_processor.py inbox` - List all items in Inbox
- `python scripts/task_processor.py process <file>` - Move file from Inbox to Needs_Action
- `python scripts/task_processor.py complete <file>` - Move file from Needs_Action to Done
- `python scripts/task_processor.py status` - Show status of all folders

## Usage

This skill manages the task workflow pipeline for the AI Employee Vault.
