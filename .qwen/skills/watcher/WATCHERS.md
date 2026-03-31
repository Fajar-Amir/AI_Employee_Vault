# Watcher Architecture

The Watcher layer is your AI Employee's **sensory system**. These lightweight Python scripts run continuously, monitoring various inputs and creating actionable files for Claude to process.

## Overview

```
┌─────────────────────────────────────────────────────────────┐
│                      Watcher Layer                          │
├─────────────────┬─────────────────┬─────────────────────────┤
│  FileSystem     │     Gmail       │      WhatsApp           │
│  Watcher        │     Watcher     │      Watcher            │
│                 │                 │                         │
│  • Drop folder  │  • Unread       │  • Keyword              │
│  • File drops   │    emails       │    matching             │
│  • Real-time    │  • Important    │  • Chat                 │
│    monitoring   │    messages     │    notifications        │
└────────┬────────┴────────┬────────┴──────────┬──────────────┘
         │                 │                    │
         ▼                 ▼                    ▼
┌─────────────────────────────────────────────────────────────┐
│                   Needs_Action Folder                        │
│  • EMAIL_*.md  • FILE_DROP_*.md  • WHATSAPP_*.md            │
└─────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────┐
│                    Claude Processing                         │
│  • Read action files                                        │
│  • Take appropriate actions                                 │
│  • Move to Done when complete                               │
└─────────────────────────────────────────────────────────────┘
```

## Core Watcher Pattern

All Watchers follow this structure:

```python
# base_watcher.py - Template for all watchers
from base_watcher import BaseWatcher

class MyWatcher(BaseWatcher):
    def check_for_updates(self) -> list:
        '''Return list of new items to process'''
        pass
    
    def create_action_file(self, item) -> Path:
        '''Create .md file in Needs_Action folder'''
        pass
```

## Available Watchers

### 1. File System Watcher

Monitors a folder for new files using `watchdog` for efficient real-time monitoring.

**Setup:**
```bash
pip install watchdog
```

**Commands:**
```bash
# Start real-time monitoring
python .qwen/skills/watcher/scripts/watcher.py filesystem start

# Single poll
python .qwen/skills/watcher/scripts/watcher.py filesystem poll

# Check status
python .qwen/skills/watcher/scripts/watcher.py filesystem status

# Custom drop folder
python .qwen/skills/watcher/scripts/watcher.py filesystem start --drop-folder "C:/Downloads"
```

**Features:**
- Real-time file system monitoring
- Automatic text preview for supported file types
- Human-readable file size formatting
- State persistence (remembers processed files)

---

### 2. Gmail Watcher

Monitors Gmail for unread messages using the Google Gmail API.

**Setup:**
```bash
# Install Google API libraries
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib

# Create OAuth credentials at https://console.cloud.google.com/
# Download credentials.json to .qwen/skills/watcher/credentials/

# Authenticate (one-time)
python .qwen/skills/watcher/scripts/watcher.py gmail auth
```

**Commands:**
```bash
# Start monitoring
python .qwen/skills/watcher/scripts/watcher.py gmail start

# Single poll
python .qwen/skills/watcher/scripts/watcher.py gmail poll

# Check status
python .qwen/skills/watcher/scripts/watcher.py gmail status

# Custom credentials path
python .qwen/skills/watcher/scripts/watcher.py gmail start --credentials /path/to/credentials.json
```

**Features:**
- OAuth 2.0 authentication
- Session token persistence
- Extracts full email content
- Creates structured action files with headers

---

### 3. WhatsApp Watcher

Monitors WhatsApp Web for messages containing keywords using Playwright.

**⚠️ Warning:** Be aware of WhatsApp's Terms of Service. Personal use only.

**Setup:**
```bash
# Install Playwright
pip install playwright
playwright install

# Create session (scan QR code)
python .qwen/skills/watcher/scripts/watcher.py whatsapp session
```

**Commands:**
```bash
# Start monitoring
python .qwen/skills/watcher/scripts/watcher.py whatsapp start

# Single poll
python .qwen/skills/watcher/scripts/watcher.py whatsapp poll

# Check status
python .qwen/skills/watcher/scripts/watcher.py whatsapp status

# Custom keywords
python .qwen/skills/watcher/scripts/watcher.py whatsapp poll --keywords urgent invoice payment asap
```

**Default Keywords:** `urgent`, `asap`, `invoice`, `payment`, `help`

**Features:**
- Browser session persistence
- Keyword-based filtering
- Chat name extraction
- Message preview in action files

---

## Action File Format

All watchers create markdown files with frontmatter:

```markdown
---
type: email  # or file_drop, whatsapp_message
from: sender@example.com
received: 2026-03-30T10:00:00
priority: high
status: pending
---

# Content

## Details
- Information here

## Suggested Actions
- [ ] Action item 1
- [ ] Action item 2
```

## State Management

Each watcher maintains state in `.qwen/`:

| Watcher | State File | Purpose |
|---------|-----------|---------|
| FileSystem | `filesystemwatcher_state.json` | Processed file paths |
| Gmail | `gmailwatcher_state.json` | Processed message IDs |
| WhatsApp | `whatsappwatcher_state.json` | Processed chat names |

## Creating Custom Watchers

1. Create a new file in `.qwen/skills/watcher/scripts/`
2. Extend `BaseWatcher`:

```python
from base_watcher import BaseWatcher

class MyCustomWatcher(BaseWatcher):
    def check_for_updates(self) -> list:
        # Your logic to find new items
        return new_items
    
    def create_action_file(self, item) -> Path:
        # Create markdown file in Needs_Action
        content = f'''---
type: custom
received: {datetime.now().isoformat()}
---

# Content
{item}
'''
        filepath = self.needs_action / f'CUSTOM_{item.id}.md'
        filepath.write_text(content)
        return filepath
```

3. Add to `watcher.py` factory function
4. Run with: `python watcher.py custom start`

## Troubleshooting

### File System Watcher
- **Issue:** Not detecting files
- **Fix:** Check folder permissions, ensure watchdog is installed

### Gmail Watcher
- **Issue:** Authentication failed
- **Fix:** Run `auth` command, ensure credentials.json is valid
- **Issue:** No messages found
- **Fix:** Check Gmail API is enabled in Google Cloud Console

### WhatsApp Watcher
- **Issue:** Session expired
- **Fix:** Re-run `session` command and scan QR code
- **Issue:** Playwright errors
- **Fix:** Run `playwright install` to install browsers

## Best Practices

1. **Run watchers in background** (use separate terminal or task scheduler)
2. **Monitor logs** for errors
3. **Clear state** if needed by deleting `*_state.json` files
4. **Use appropriate intervals** - don't poll too frequently
5. **Review Terms of Service** for each platform
