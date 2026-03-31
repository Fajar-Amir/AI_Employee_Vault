#!/usr/bin/env python3
"""
Task Processor - Manages task workflow through the vault
Handles moving tasks: Inbox → Needs_Action → Done
"""

import os
import sys
import shutil
from datetime import datetime

# Vault root directory (go up 4 levels from scripts/)
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
VAULT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..', '..'))

# Folder paths
INBOX = os.path.join(VAULT_ROOT, "Inbox")
NEEDS_ACTION = os.path.join(VAULT_ROOT, "Needs_Action")
DONE = os.path.join(VAULT_ROOT, "Done")
DASHBOARD = os.path.join(VAULT_ROOT, "Dashboard.md")


def list_inbox():
    """List all items in Inbox."""
    if not os.path.exists(INBOX):
        return "Error: Inbox folder not found"
    files = os.listdir(INBOX)
    if not files:
        return "Inbox is empty"
    return "Inbox contents:\n" + "\n".join(f"  - {f}" for f in files)


def list_needs_action():
    """List all items in Needs_Action."""
    if not os.path.exists(NEEDS_ACTION):
        return "Error: Needs_Action folder not found"
    files = os.listdir(NEEDS_ACTION)
    if not files:
        return "Needs_Action is empty"
    return "Needs_Action contents:\n" + "\n".join(f"  - {f}" for f in files)


def list_done():
    """List all items in Done."""
    if not os.path.exists(DONE):
        return "Error: Done folder not found"
    files = os.listdir(DONE)
    if not files:
        return "Done is empty"
    return "Done contents:\n" + "\n".join(f"  - {f}" for f in files)


def process_task(filename):
    """Move a task from Inbox to Needs_Action."""
    source = os.path.join(INBOX, filename)
    dest = os.path.join(NEEDS_ACTION, filename)
    
    if not os.path.exists(source):
        return f"Error: File not found in Inbox: {filename}"
    
    shutil.move(source, dest)
    update_dashboard()
    return f"Processed: {filename} moved from Inbox → Needs_Action"


def complete_task(filename):
    """Move a task from Needs_Action to Done."""
    source = os.path.join(NEEDS_ACTION, filename)
    dest = os.path.join(DONE, filename)
    
    if not os.path.exists(source):
        return f"Error: File not found in Needs_Action: {filename}"
    
    shutil.move(source, dest)
    update_dashboard()
    return f"Completed: {filename} moved from Needs_Action → Done"


def get_status():
    """Get status of all folders."""
    inbox_count = len(os.listdir(INBOX)) if os.path.exists(INBOX) else 0
    needs_action_count = len(os.listdir(NEEDS_ACTION)) if os.path.exists(NEEDS_ACTION) else 0
    done_count = len(os.listdir(DONE)) if os.path.exists(DONE) else 0
    
    return f"""Task Status:
  Inbox:        {inbox_count} item(s)
  Needs_Action: {needs_action_count} item(s)
  Done:         {done_count} item(s)
"""


def update_dashboard():
    """Update the Dashboard.md with current status."""
    inbox_count = len(os.listdir(INBOX)) if os.path.exists(INBOX) else 0
    needs_action_count = len(os.listdir(NEEDS_ACTION)) if os.path.exists(NEEDS_ACTION) else 0
    done_count = len(os.listdir(DONE)) if os.path.exists(DONE) else 0
    
    content = f"""# AI Employee Dashboard

---

## Tasks
- Pending: {inbox_count}
- In Progress: {needs_action_count}
- Completed: {done_count}

## System Status
- AI: Active
- Last Update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Notes
-
"""
    with open(DASHBOARD, 'w', encoding='utf-8') as f:
        f.write(content)


def main():
    if len(sys.argv) < 2:
        print("Usage: task_processor.py <command> [args]")
        print("Commands: inbox, process, complete, status")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "inbox":
        print(list_inbox())
    elif command == "needs_action":
        print(list_needs_action())
    elif command == "done":
        print(list_done())
    elif command == "process" and len(sys.argv) >= 3:
        print(process_task(sys.argv[2]))
    elif command == "complete" and len(sys.argv) >= 3:
        print(complete_task(sys.argv[2]))
    elif command == "status":
        print(get_status())
    else:
        print(f"Unknown command or missing arguments: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
