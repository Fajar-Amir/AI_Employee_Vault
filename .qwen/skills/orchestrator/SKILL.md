# Orchestrator Skill

Coordinates AI Employee actions and approval workflows. Monitors the Approved folder and executes actions via MCP servers.

## Overview

The Orchestrator is the action layer of the AI Employee system. It:
- Monitors the `/Approved` folder for approved actions
- Executes actions (payments, emails, browser actions) via MCP servers
- Moves completed actions to `/Done`
- Maintains state and logs execution history

## Architecture

```
Pending_Approval → [Human Review] → Approved → Orchestrator → Done
                                      ↓
                                  Rejected
```

## Commands

### Orchestrator

```bash
# Start continuous monitoring
python .qwen/skills/orchestrator/scripts/orchestrator.py start

# Run single cycle
python .qwen/skills/orchestrator/scripts/orchestrator.py run

# Check status
python .qwen/skills/orchestrator/scripts/orchestrator.py status

# Dry run (no actual execution)
python .qwen/skills/orchestrator/scripts/orchestrator.py run --dry-run
```

### Approval Manager

```bash
# Check approval system status
python .qwen/skills/orchestrator/scripts/approval_manager.py status

# Create payment approval
python .qwen/skills/orchestrator/scripts/approval_manager.py create_payment \
  --amount 500 --recipient "Client A" --reference "Invoice #1234"

# Create email send approval
python .qwen/skills/orchestrator/scripts/approval_manager.py create_email \
  --to "user@example.com" --subject "Test" --body "Message"

# Create browser action approval
python .qwen/skills/orchestrator/scripts/approval_manager.py create_browser \
  --action "click" --url "https://example.com" --description "Click button"
```

## Approval Request Format

All approval requests are markdown files with frontmatter:

```markdown
---
type: approval_request
action: payment
id: PAYMENT_Recipient_20260331_120000
created: 2026-03-31T12:00:00
expires: 2026-04-01T12:00:00
status: pending
---

# Approval Request: Payment_Recipient_20260331

## Request Details
- **Amount:** $500.00
- **Recipient:** Test Client
- **Reference:** Invoice #001
```

## Human-in-the-Loop (HITL)

For sensitive actions, the system requires human approval:

1. **Create Request** - AI creates approval file in `/Pending_Approval`
2. **Human Review** - Human reviews and moves to `/Approved` or `/Rejected`
3. **Execution** - Orchestrator processes approved files
4. **Completion** - File moved to `/Done`

## Supported Action Types

| Action Type | Description | Approval Required |
|-------------|-------------|-------------------|
| `payment` | Payment processing | Yes |
| `email_send` | Send emails | Yes |
| `browser_action` | Browser automation | Yes |

## State Management

The orchestrator maintains state in `.qwen/orchestrator_log.json`:
- List of processed files
- Execution timestamps
- Error logs

## Troubleshooting

### Issue: Approved files not being processed
**Fix:** Check orchestrator is running: `python orchestrator.py status`

### Issue: Actions failing silently
**Fix:** Run with `--dry-run` first to verify action parsing

### Issue: MCP server errors
**Fix:** Ensure MCP servers are configured in `~/.config/claude-code/mcp.json`

## Best Practices

1. Always review approval requests before moving to `/Approved`
2. Use `--dry-run` for testing new action types
3. Monitor orchestrator logs for errors
4. Set appropriate check intervals for continuous mode
