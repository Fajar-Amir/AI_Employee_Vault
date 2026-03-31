#!/usr/bin/env python3
"""
WhatsApp Watcher - Monitors WhatsApp Web for messages with keywords
Uses Playwright for browser automation of WhatsApp Web.

WARNING: Be aware of WhatsApp's Terms of Service when using automation.
Personal use only. Commercial automation may violate ToS.

Setup:
1. Install playwright: pip install playwright
2. Install browsers: playwright install
3. Run once to create session: python whatsapp_watcher.py session
"""

import os
import sys
import logging
from pathlib import Path
from datetime import datetime
import json

# Add parent directory to path for imports
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from base_watcher import BaseWatcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Try to import Playwright (optional dependency)
try:
    from playwright.sync_api import sync_playwright, TimeoutError
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class WhatsAppWatcher(BaseWatcher):
    """Watches WhatsApp Web for messages containing keywords."""
    
    WHATSAPP_URL = 'https://web.whatsapp.com'
    
    def __init__(self, vault_path: str, session_path: str = None, 
                 keywords: list = None, check_interval: int = 60):
        """
        Initialize the WhatsApp watcher.
        
        Args:
            vault_path: Path to the vault root directory
            session_path: Path to store browser session data
            keywords: List of keywords to trigger action files
            check_interval: Seconds between checks
        """
        super().__init__(vault_path, check_interval=check_interval)
        self.session_path = Path(session_path) if session_path else None
        self.keywords = keywords or ['urgent', 'asap', 'invoice', 'payment', 'help', 'important']
        self.processed_chats = set()
        
        if not PLAYWRIGHT_AVAILABLE:
            self.logger.warning('Playwright not installed. Run: pip install playwright && playwright install')
    
    def load_state(self) -> dict:
        """Load processed chat IDs."""
        state = super().load_state()
        self.processed_chats = set(state.get('processed_chats', []))
        return state
    
    def save_state(self):
        """Save processed chat IDs."""
        super().save_state({'processed_chats': list(self.processed_chats)})
    
    def create_session(self):
        """Create a browser session for WhatsApp Web authentication."""
        if not PLAYWRIGHT_AVAILABLE:
            print('Playwright not installed.')
            print('Run: pip install playwright && playwright install')
            return False
        
        session_dir = self.session_path or (self.vault_path / '.qwen' / 'whatsapp_session')
        session_dir = Path(session_dir)
        session_dir.mkdir(parents=True, exist_ok=True)
        
        print(f'Session directory: {session_dir}')
        print(f'Opening WhatsApp Web...')
        print('Scan the QR code with your WhatsApp mobile app.')
        print('Press Ctrl+C after the page loads to save the session.')
        
        with sync_playwright() as p:
            browser = p.chromium.launch_persistent_context(
                str(session_dir),
                headless=False,  # Show browser for QR scan
                args=['--no-sandbox']
            )
            page = browser.pages[0] if browser.pages else browser.new_page()
            page.goto(self.WHATSAPP_URL)
            
            try:
                # Wait for user to scan QR and page to load
                page.wait_for_selector('[data-testid="chat-list"]', timeout=120000)
                print('WhatsApp loaded successfully!')
                print('Session saved. You can now run the watcher in headless mode.')
            except TimeoutError:
                print('Timeout waiting for WhatsApp to load.')
                print('Make sure you scanned the QR code.')
            
            browser.close()
        
        return True
    
    def check_for_updates(self) -> list:
        """Check WhatsApp Web for new messages with keywords."""
        if not PLAYWRIGHT_AVAILABLE:
            return []
        
        session_dir = self.session_path or (self.vault_path / '.qwen' / 'whatsapp_session')
        
        if not session_dir.exists():
            self.logger.warning('Session not found. Run "session" command first.')
            return []
        
        messages = []
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    str(session_dir),
                    headless=True,
                    args=['--no-sandbox']
                )
                page = browser.pages[0] if browser.pages else browser.new_page()
                
                try:
                    page.goto(self.WHATSAPP_URL, timeout=30000)
                    page.wait_for_selector('[data-testid="chat-list"]', timeout=10000)
                    
                    # Find chats with unread messages
                    # Note: WhatsApp Web selectors may change over time
                    chats = page.query_selector_all('[role="listitem"]')
                    
                    for chat in chats:
                        try:
                            # Check for unread indicator
                            unread_badge = chat.query_selector('[aria-label*="unread"]')
                            if not unread_badge:
                                # Also check for visual unread indicator
                                if 'unread' not in chat.inner_text().lower():
                                    continue
                            
                            chat_text = chat.inner_text()
                            
                            # Check if any keyword is present
                            chat_lower = chat_text.lower()
                            if any(kw in chat_lower for kw in self.keywords):
                                # Extract chat name/number
                                chat_name = chat_text.split('\n')[0] if '\n' in chat_text else 'Unknown'
                                messages.append({
                                    'chat': chat_name,
                                    'text': chat_text,
                                    'keywords_found': [kw for kw in self.keywords if kw in chat_lower]
                                })
                        except Exception as e:
                            self.logger.debug(f'Error processing chat: {e}')
                            continue
                    
                    browser.close()
                    
                except TimeoutError:
                    self.logger.warning('Timeout loading WhatsApp Web')
                    browser.close()
                    
        except Exception as e:
            self.logger.error(f'Error checking WhatsApp: {e}')
        
        return messages
    
    def create_action_file(self, message: dict) -> Path:
        """
        Create an action file for a WhatsApp message.
        
        Args:
            message: Dict with chat, text, and keywords_found
            
        Returns:
            Path to the created action file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        chat_safe = message['chat'][:30].replace(' ', '_').replace('/', '_')
        filename = f'WHATSAPP_{chat_safe}_{timestamp}.md'
        
        content = f'''---
type: whatsapp_message
chat: {message['chat']}
received: {datetime.now().isoformat()}
keywords: {','.join(message['keywords_found'])}
status: pending
priority: high
---

# WhatsApp Message Alert

## Chat Information
- **Chat:** {message['chat']}
- **Received:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **Keywords Detected:** {', '.join(message['keywords_found'])}

## Message Preview
```
{message['text']}
```

## Suggested Actions
- [ ] Review message content
- [ ] Respond if needed
- [ ] Create follow-up task
- [ ] Archive after processing

---
*Processed by WhatsApp Watcher*
*Note: WhatsApp automation should comply with WhatsApp Terms of Service*
'''
        
        action_path = self.needs_action / filename
        action_path.write_text(content, encoding='utf-8')
        
        self.processed_chats.add(message['chat'])
        self.save_state()
        self.logger.info(f'Created action file for WhatsApp chat: {message["chat"]}')
        
        return action_path
    
    def run_once(self) -> list:
        """Run a single check iteration."""
        if not PLAYWRIGHT_AVAILABLE:
            self.logger.warning('Playwright not available')
            return []
        return super().run_once()


def main():
    """CLI entry point."""
    import argparse

    # Get vault root (4 levels up from scripts/)
    VAULT_ROOT = Path(SCRIPT_DIR).parents[3]
    DEFAULT_SESSION = VAULT_ROOT / '.qwen' / 'whatsapp_session'

    parser = argparse.ArgumentParser(description='WhatsApp Watcher')
    parser.add_argument('command', choices=['session', 'poll', 'status', 'start'],
                        help='Command to run')
    parser.add_argument('--vault', type=str, default=str(VAULT_ROOT),
                        help='Vault root path')
    parser.add_argument('--session', type=str, default=str(DEFAULT_SESSION),
                        help='Path to browser session directory')
    parser.add_argument('--keywords', type=str, nargs='+',
                        default=['urgent', 'asap', 'invoice', 'payment', 'help'],
                        help='Keywords to watch for')
    parser.add_argument('--interval', type=int, default=60,
                        help='Check interval in seconds')

    args = parser.parse_args()

    watcher = WhatsAppWatcher(
        args.vault,
        args.session,
        args.keywords,
        args.interval
    )

    if args.command == 'session':
        print('Creating WhatsApp session...')
        watcher.create_session()
    elif args.command == 'poll':
        files = watcher.run_once()
        print(f'Found {len(files)} matching chat(s)')
        for f in files:
            print(f'  - {f}')
    elif args.command == 'status':
        print(f'Processed chats: {len(watcher.processed_chats)}')
        print(f'Session exists: {Path(args.session).exists()}')
        print(f'Playwright available: {PLAYWRIGHT_AVAILABLE}')
        print(f'Keywords: {", ".join(watcher.keywords)}')
    elif args.command == 'start':
        if not Path(args.session).exists():
            print('Session not found. Run "session" command first.')
            sys.exit(1)
        if not PLAYWRIGHT_AVAILABLE:
            print('Playwright not installed.')
            sys.exit(1)
        watcher.run()


if __name__ == '__main__':
    main()
