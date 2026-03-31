# AI Employee Architecture

This document describes the complete architecture of the AI Employee system.

## Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AI Employee Architecture                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                     │
│  │   Watchers  │    │   Claude    │    │   MCP       │                     │
│  │  (Sensory)  │───▶│   (Brain)   │───▶│   Servers   │                     │
│  │             │    │             │    │   (Hands)   │                     │
│  └─────────────┘    └─────────────┘    └─────────────┘                     │
│         │                  │                  │                             │
│         │                  │                  │                             │
│         ▼                  ▼                  ▼                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Obsidian Vault (Memory)                          │   │
│  │  ┌──────────┐ ┌──────────────┐ ┌────────────────┐ ┌──────────────┐ │   │
│  │  │  Inbox   │ │ Needs_Action │ │ PendingApproval│ │    Done      │ │   │
│  │  └──────────┘ └──────────────┘ └────────────────┘ └──────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │              Persistence Layer (Ralph Wiggum Loop)                  │   │
│  │         Keeps Claude working until task completion                  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Components

### A. Watchers (Sensory System)

Watchers monitor external inputs and create actionable files in the vault.

| Watcher | Monitors | Output |
|---------|----------|--------|
| FileSystem | Drop folders | `FILE_DROP_*.md` |
| Gmail | Unread emails | `EMAIL_*.md` |
| WhatsApp | Keyword messages | `WHATSAPP_*.md` |

**Location:** `.qwen/skills/watcher/scripts/`

```bash
# Start a watcher
python .qwen/skills/watcher/scripts/watcher.py filesystem start

# Check status
python .qwen/skills/watcher/scripts/watcher.py filesystem status
```

### B. Claude Code (Brain / Reasoning)

Claude Code processes action files and makes decisions:

1. **Read:** Checks `/Needs_Action` and other folders
2. **Think:** Analyzes content and determines next steps
3. **Plan:** Creates `Plan.md` with checkboxes for next steps
4. **Act:** Uses MCP servers or creates approval requests

### C. MCP Servers (Hands / Action)

Model Context Protocol servers expose capabilities to Claude:

| Server | Capabilities | Use Case |
|--------|--------------|----------|
| filesystem | Read, write, list files | Built-in vault access |
| email-mcp | Send, draft, search emails | Gmail integration |
| browser-mcp | Navigate, click, fill forms | Payment portals |
| calendar-mcp | Create, update events | Scheduling |
| slack-mcp | Send messages, read channels | Team communication |

**Configuration:** `.qwen/mcp_config_template.json`

```bash
# Copy to Claude Code config
cp .qwen/mcp_config_template.json ~/.config/claude-code/mcp.json
```

### D. Human-in-the-Loop (HITL)

For sensitive actions, Claude creates approval requests instead of acting directly:

```
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│  Pending_Approval│─────▶│    Approved     │─────▶│   Orchestrator  │
│                 │      │                 │      │   Executes      │
│  User reviews   │      │  User moves     │      │   MCP actions   │
└─────────────────┘      └─────────────────┘      └─────────────────┘
         │                        │
         │                        ▼
         │                 ┌─────────────────┐
         └────────────────▶│    Rejected     │
                           │  (No action)    │
                           └─────────────────┘
```

**Approval Types:**
- Payments
- Email sends
- Browser actions
- Custom actions

```bash
# Check approval status
python .qwen/skills/orchestrator/scripts/approval_manager.py status

# Create approval request
python .qwen/skills/orchestrator/scripts/approval_manager.py create_payment \
  --amount 500 --recipient "Client A" --reference "Invoice #1234"
```

### E. Orchestrator (Action Executor)

The orchestrator monitors the Approved folder and executes actions:

```bash
# Start orchestrator (continuous)
python .qwen/skills/orchestrator/scripts/orchestrator.py start

# Run once
python .qwen/skills/orchestrator/scripts/orchestrator.py run

# Check status
python .qwen/skills/orchestrator/scripts/orchestrator.py status
```

### F. Ralph Wiggum (Persistence Loop)

The Ralph Wiggum pattern keeps Claude working autonomously until tasks are complete:

```
┌──────────────────────────────────────────────────────────────┐
│                    Ralph Wiggum Loop                         │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  1. Claude works on task                                     │
│  2. Claude tries to exit                                     │
│  3. Stop hook checks: Is task complete?                      │
│     - YES → Allow exit                                       │
│     - NO → Block exit, re-inject prompt                      │
│  4. Claude sees its previous output + prompt                 │
│  5. Repeat until complete or max iterations                  │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

**Completion Strategies:**

1. **Promise-based:** Claude outputs `<promise>TASK_COMPLETE</promise>`
2. **File movement:** Task file moved to `/Done` folder

```bash
# Start a Ralph loop
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py start \
  "Process all files in /Needs_Action" \
  --promise "TASK_COMPLETE" \
  --max-iterations 10

# Check status
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py status
```

## Folder Structure

```
AI_Employee_Vault/
├── Inbox/                 # New items from watchers
├── Needs_Action/          # Items requiring action
├── Pending_Approval/      # Awaiting human approval
├── Approved/              # Approved actions (orchestrator picks up)
├── Rejected/              # Rejected actions
├── Done/                  # Completed tasks
├── Tasks/                 # Ralph Wiggum task state files
├── Dashboard.md           # System status
├── Company_Handbook.md    # Rules and procedures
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
└── requirements.txt
```

## Workflows

### Standard Task Flow

```
1. Watcher detects input → Creates file in Inbox
2. File moved to Needs_Action
3. Claude processes file
4. If action requires approval:
   a. Create approval request in Pending_Approval
   b. Human reviews and moves to Approved/Rejected
   c. Orchestrator executes approved actions
5. Move to Done
```

### Ralph Wiggum Flow

```
1. Start Ralph loop with prompt
2. Claude processes task
3. Stop hook intercepts exit
4. Check completion:
   - Complete → Allow exit
   - Incomplete → Re-inject prompt
5. Repeat until done or max iterations
```

### Approval Flow

```
1. Claude detects sensitive action
2. Creates approval request file:
   ---
   type: approval_request
   action: payment
   amount: 500.00
   ---
3. Human reviews in Pending_Approval
4. Human moves to Approved (or Rejected)
5. Orchestrator executes action
6. File moved to Done
```

## Commands Reference

### Watchers
```bash
python .qwen/skills/watcher/scripts/watcher.py <type> <command>
# Types: filesystem, gmail, whatsapp
# Commands: start, poll, status, auth, session
```

### Task Processor
```bash
python .qwen/skills/task-processor/scripts/task_processor.py <command>
# Commands: inbox, process, complete, status
```

### Approval Manager
```bash
python .qwen/orchestrator/approval_manager.py <command>
# Commands: status, check, process, create_payment, create_email, create_browser
```

### Orchestrator
```bash
python .qwen/orchestrator/orchestrator.py <command>
# Commands: start, run, status
```

### Ralph Wiggum
```bash
python .qwen/plugins/ralph_wiggum.py <command>
# Commands: start, status, check-exit, list
```

## Configuration

### MCP Servers

Edit `~/.config/claude-code/mcp.json`:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "--allowed-directories", "/path/to/vault"]
    }
  }
}
```

### Ralph Wiggum

Task state is stored in `.qwen/ralph_state/`

## Best Practices

1. **Always use HITL for sensitive actions** (payments, external communications)
2. **Set reasonable max iterations** for Ralph loops (5-10 typical)
3. **Monitor orchestrator logs** for execution status
4. **Review Pending_Approval regularly** to avoid bottlenecks
5. **Use completion promises** for clear task boundaries

## Troubleshooting

### Ralph loop won't stop
- Check if completion promise is being detected
- Verify task file moves to Done
- Reduce max_iterations

### Approval not executing
- Check orchestrator is running
- Verify file is in Approved folder
- Check orchestrator logs for errors

### Watcher not detecting files
- Check folder permissions
- Verify correct drop folder path
- Check watcher logs
