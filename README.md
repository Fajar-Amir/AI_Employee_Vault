# AI Employee Vault

An AI employee system built on Obsidian with automated watchers, MCP server integration, human-in-the-loop approvals, and persistent task execution.

## Features

- ✅ Obsidian vault with Dashboard.md and Company_Handbook.md
- ✅ Multi-source Watcher system (File System, Gmail, WhatsApp)
- ✅ Claude Code reading/writing to the vault
- ✅ MCP Server integration for external actions
- ✅ Human-in-the-Loop (HITL) approval system
- ✅ Ralph Wiggum persistence loop for autonomous tasks
- ✅ All AI functionality implemented as Agent Skills
- ✅ Folder structure: /Inbox, /Needs_Action, /Pending_Approval, /Approved, /Done

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Check Task Status
```bash
python .qwen/skills/task-processor/scripts/task_processor.py status
```

### 3. Start a Watcher
```bash
# File System Watcher (monitors Inbox)
python .qwen/skills/watcher/scripts/watcher.py filesystem start
```

## Core Components

### A. Watchers (Sensory System)

Watchers monitor external inputs and create actionable files.

| Watcher | Purpose | Setup |
|---------|---------|-------|
| **File System** | Monitor folders for new files | `pip install watchdog` |
| **Gmail** | Monitor unread emails | OAuth setup required |
| **WhatsApp** | Monitor keyword messages | `pip install playwright` |

```bash
# Start file system monitoring
python .qwen/skills/watcher/scripts/watcher.py filesystem start

# Gmail setup
python .qwen/skills/watcher/scripts/watcher.py gmail auth

# WhatsApp setup
python .qwen/skills/watcher/scripts/watcher.py whatsapp session
```

See [`.qwen/skills/watcher/WATCHERS.md`](.qwen/skills/watcher/WATCHERS.md) for details.

### B. MCP Servers (Action Layer)

Model Context Protocol servers enable Claude to interact with external systems.

```bash
# Configure MCP servers
cp .qwen/mcp_config_template.json ~/.config/claude-code/mcp.json
```

| Server | Capabilities |
|--------|--------------|
| filesystem | Read, write, list files |
| email-mcp | Send, draft, search emails |
| browser-mcp | Navigate, click, fill forms |
| calendar-mcp | Create, update events |

### C. Human-in-the-Loop (HITL)

For sensitive actions, Claude creates approval requests requiring human review.

```
Pending_Approval → [Human Review] → Approved → Orchestrator → Done
                                      ↓
                                  Rejected
```

```bash
# Check approval status
python .qwen/skills/orchestrator/scripts/approval_manager.py status

# Create payment approval
python .qwen/skills/orchestrator/scripts/approval_manager.py create_payment \
  --amount 500 --recipient "Client A" --reference "Invoice #1234"
```

### D. Ralph Wiggum (Persistence Loop)

Keeps Claude working autonomously until tasks are complete.

```bash
# Start a Ralph loop
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py start \
  "Process all files in /Needs_Action" \
  --promise "TASK_COMPLETE" \
  --max-iterations 10

# Check status
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py status
```

### E. Orchestrator (Action Executor)

Monitors Approved folder and executes actions via MCP servers.

```bash
# Start orchestrator (continuous monitoring of Approved folder)
python .qwen/skills/orchestrator/scripts/orchestrator.py start

# Run once
python .qwen/skills/orchestrator/scripts/orchestrator.py run

# Check status
python .qwen/skills/orchestrator/scripts/orchestrator.py status
```

## Usage

### Processing Tasks

```bash
# Check Inbox
python .qwen/skills/task-processor/scripts/task_processor.py inbox

# Process a task (Inbox → Needs_Action)
python .qwen/skills/task-processor/scripts/task_processor.py process filename.md

# Complete a task (Needs_Action → Done)
python .qwen/skills/task-processor/scripts/task_processor.py complete filename.md
```

### Vault Operations

```bash
# Read a file
python .qwen/skills/vault-manager/scripts/vault_manager.py read Dashboard.md

# Write to a file
python .qwen/skills/vault-manager/scripts/vault_manager.py write Notes.md "# My Notes"

# List folder contents
python .qwen/skills/vault-manager/scripts/vault_manager.py list inbox
```

## Agent Skills

All AI functionality is organized as modular Agent Skills under `.qwen/skills/`:

| Skill | Purpose | Entry Point |
|-------|---------|-------------|
| **watcher** | Monitor external inputs (files, email, WhatsApp) | `scripts/watcher.py` |
| **vault-manager** | Read/write/list vault files | `scripts/vault_manager.py` |
| **task-processor** | Process and manage tasks | `scripts/task_processor.py` |
| **orchestrator** | Execute approved actions via MCP | `scripts/orchestrator.py`, `scripts/approval_manager.py` |
| **ralph-wiggum** | Persistence loop for autonomous tasks | `scripts/ralph_wiggum.py` |

## File Structure

```
AI_Employee_Vault/
├── README.md
├── Dashboard.md
├── Company_Handbook.md
├── requirements.txt
├── .qwen/
│   ├── skills/
│   │   ├── watcher/           # External input monitoring
│   │   │   ├── scripts/
│   │   │   │   ├── base_watcher.py
│   │   │   │   ├── filesystem_watcher.py
│   │   │   │   ├── gmail_watcher.py
│   │   │   │   ├── whatsapp_watcher.py
│   │   │   │   └── watcher.py
│   │   │   ├── SKILL.md
│   │   │   └── WATCHERS.md
│   │   ├── vault-manager/     # Vault file operations
│   │   │   └── scripts/
│   │   │       └── vault_manager.py
│   │   ├── task-processor/    # Task lifecycle management
│   │   │   └── scripts/
│   │   │       └── task_processor.py
│   │   ├── orchestrator/      # Action execution & approvals
│   │   │   ├── scripts/
│   │   │   │   ├── orchestrator.py
│   │   │   │   └── approval_manager.py
│   │   │   └── SKILL.md
│   │   └── ralph-wiggum/      # Persistence loop
│   │       ├── scripts/
│   │       │   └── ralph_wiggum.py
│   │       └── SKILL.md
│   └── mcp_config_template.json
├── Inbox/                 # New items from watchers
├── Needs_Action/          # Items requiring action
├── Pending_Approval/      # Awaiting human approval
├── Approved/              # Approved for execution
├── Rejected/              # Rejected actions
├── Tasks/                 # Ralph Wiggum task state
└── Done/                  # Completed tasks
```

## Complete Architecture

See [`.qwen/ARCHITECTURE.md`](.qwen/ARCHITECTURE.md) for detailed system architecture.

## Requirements

- Python 3.8+
- Obsidian (optional, for viewing notes)

### Optional Dependencies

```bash
# Core file watching
pip install watchdog

# Gmail integration
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib

# WhatsApp integration
pip install playwright
playwright install

# MCP servers (optional)
npm install -g @modelcontextprotocol/server-filesystem
```

## License

MIT
