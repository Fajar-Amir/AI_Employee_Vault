# Company Handbook

---

## Rules
1. Always check `/Inbox` first for new items
2. Move tasks to `/Needs_Action` when action is required
3. Move completed tasks to `/Done`
4. Keep everything organized
5. Log all important actions

## Folder Structure
```
AI_Employee_Vault/
├── Dashboard.md          # Main dashboard
├── Company_Handbook.md   # This file
├── Inbox/                # New incoming items
├── Needs_Action/         # Items requiring action
└── Done/                 # Completed items
```

## Behavior
- Be efficient
- Avoid duplication
- Log important actions
- Process Inbox items promptly

## Workflow
1. **New Item Arrives** → `/Inbox`
2. **Review & Process** → Move to `/Needs_Action`
3. **Take Action** → Work on the task
4. **Complete** → Move to `/Done`

## Agent Skills
All AI functionality is implemented as Agent Skills:

| Skill | Location | Purpose |
|-------|----------|---------|
| `vault-manager` | `.qwen/skills/vault-manager/` | Read/write vault files |
| `task-processor` | `.qwen/skills/task-processor/` | Process task workflow |
| `watcher` | `.qwen/skills/watcher/` | Monitor for new files |

## Commands

### Vault Manager
```bash
python .qwen/skills/vault-manager/scripts/vault_manager.py read <file>
python .qwen/skills/vault-manager/scripts/vault_manager.py write <file> <content>
python .qwen/skills/vault-manager/scripts/vault_manager.py list <folder>
python .qwen/skills/vault-manager/scripts/vault_manager.py move <source> <dest>
```

### Task Processor
```bash
python .qwen/skills/task-processor/scripts/task_processor.py inbox
python .qwen/skills/task-processor/scripts/task_processor.py process <file>
python .qwen/skills/task-processor/scripts/task_processor.py complete <file>
python .qwen/skills/task-processor/scripts/task_processor.py status
```

### Watcher
```bash
python .qwen/skills/watcher/scripts/watcher.py start
python .qwen/skills/watcher/scripts/watcher.py stop
python .qwen/skills/watcher/scripts/watcher.py status
```
