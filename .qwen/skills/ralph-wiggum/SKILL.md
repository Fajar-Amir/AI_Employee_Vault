# Ralph Wiggum Skill

Persistence loop for AI Employee. Intercepts Claude's exit and re-injects prompts until tasks are complete.

## Overview

Ralph Wiggum keeps Claude working autonomously on tasks until they're complete or max iterations are reached. It's designed for multi-step tasks that require persistence.

## How It Works

```
Start Task → Claude Works → Check Completion → Complete?
                                      ↓
                            No → Re-inject Prompt
                            Yes → Move to Done
```

## Commands

```bash
# Start a Ralph loop with completion promise
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py start \
  "Process all files in /Needs_Action" --promise "TASK_COMPLETE"

# Start with max iterations
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py start \
  "Review and categorize documents" --max-iterations 5

# Check status of all tasks
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py status

# List all tasks
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py list

# Check if exit should be blocked (for integration)
python .qwen/skills/ralph-wiggum/scripts/ralph_wiggum.py check-exit \
  --task-id task_20260331_120000 --output "Some output"
```

## Completion Detection

Ralph Wiggum detects task completion in three ways:

| Method | Description | Example |
|--------|-------------|---------|
| **Promise String** | Look for specific text in output | `--promise "TASK_COMPLETE"` |
| **File Movement** | Task file moved to /Done | Automatic |
| **Max Iterations** | Stop after N iterations | `--max-iterations 10` |

## Task File Format

Tasks are stored in `/Tasks` folder:

```markdown
---
type: task
id: task_20260331_120000
prompt: Process all files...
started: 2026-03-31T12:00:00
max_iterations: 10
status: running
---

# Task: task_20260331_120000

## Prompt
Process all files in /Needs_Action

## Completion Criteria
Look for: TASK_COMPLETE

## Iterations
3 / 10
```

## State Management

Task state is stored in `.qwen/ralph_state/`:
- `task_*.json` - Task state files with iteration count, output, etc.

## Usage Patterns

### Pattern 1: File Processing Loop
```bash
python ralph_wiggum.py start \
  "Process all files in /Inbox. Move each to appropriate folder." \
  --promise "ALL_FILES_PROCESSED" \
  --max-iterations 20
```

### Pattern 2: Research Task
```bash
python ralph_wiggum.py start \
  "Research competitor pricing and create summary document." \
  --max-iterations 5
```

### Pattern 3: Cleanup Task
```bash
python ralph_wiggum.py start \
  "Review /Needs_Action and complete or reject each item." \
  --promise "QUEUE_EMPTY"
```

## Best Practices

1. **Set reasonable max_iterations** - Prevent infinite loops
2. **Use completion promises** - Clear success criteria
3. **Monitor task status** - Check progress with `status` command
4. **Review task files** - Located in `/Tasks` folder

## Troubleshooting

### Issue: Task stuck in loop
**Fix:** Check completion criteria, increase specificity of promise string

### Issue: Task completes too early
**Fix:** Ensure promise string only appears on true completion

### Issue: State file errors
**Fix:** Delete `.qwen/ralph_state/task_*.json` and restart
