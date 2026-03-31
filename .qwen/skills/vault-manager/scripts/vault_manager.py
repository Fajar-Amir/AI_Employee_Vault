#!/usr/bin/env python3
"""
Vault Manager - Core vault operations for AI Employee Vault
Handles read/write operations for the Obsidian vault.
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


def get_vault_path(relative_path):
    """Get absolute path within vault."""
    return os.path.join(VAULT_ROOT, relative_path)


def read_file(file_path):
    """Read content from a file."""
    abs_path = get_vault_path(file_path) if not os.path.isabs(file_path) else file_path
    if not os.path.exists(abs_path):
        return f"Error: File not found: {abs_path}"
    with open(abs_path, 'r', encoding='utf-8') as f:
        return f.read()


def write_file(file_path, content):
    """Write content to a file."""
    abs_path = get_vault_path(file_path) if not os.path.isabs(file_path) else file_path
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return f"Successfully wrote to: {abs_path}"


def list_folder(folder_name):
    """List files in a vault folder."""
    folder_map = {
        "inbox": INBOX,
        "needs_action": NEEDS_ACTION,
        "done": DONE,
    }
    folder_path = folder_map.get(folder_name.lower(), os.path.join(VAULT_ROOT, folder_name))
    if not os.path.exists(folder_path):
        return f"Error: Folder not found: {folder_path}"
    files = os.listdir(folder_path)
    return "\n".join(files) if files else "(empty)"


def move_file(source, dest):
    """Move a file from source to destination."""
    source_path = get_vault_path(source) if not os.path.isabs(source) else source
    dest_path = get_vault_path(dest) if not os.path.isabs(dest) else dest
    
    if not os.path.exists(source_path):
        return f"Error: Source file not found: {source_path}"
    
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    shutil.move(source_path, dest_path)
    return f"Moved: {source_path} -> {dest_path}"


def update_dashboard(status=None, tasks=None):
    """Update the Dashboard.md file."""
    dashboard_path = os.path.join(VAULT_ROOT, "Dashboard.md")
    content = f"""# AI Employee Dashboard

---

## Tasks
- Pending:
- In Progress:
- Completed:

## System Status
- AI: Active
- Last Update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Notes
-
"""
    write_file(dashboard_path, content)
    return "Dashboard updated"


def main():
    if len(sys.argv) < 2:
        print("Usage: vault_manager.py <command> [args]")
        print("Commands: read, write, list, move, update_dashboard")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "read" and len(sys.argv) >= 3:
        print(read_file(sys.argv[2]))
    elif command == "write" and len(sys.argv) >= 4:
        print(write_file(sys.argv[2], sys.argv[3]))
    elif command == "list" and len(sys.argv) >= 3:
        print(list_folder(sys.argv[2]))
    elif command == "move" and len(sys.argv) >= 4:
        print(move_file(sys.argv[2], sys.argv[3]))
    elif command == "update_dashboard":
        print(update_dashboard())
    else:
        print(f"Unknown command or missing arguments: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
