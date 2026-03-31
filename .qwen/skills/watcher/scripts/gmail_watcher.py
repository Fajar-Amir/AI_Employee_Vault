#!/usr/bin/env python3
"""
Gmail Watcher - Monitors Gmail for new important emails
Uses Google Gmail API to fetch unread/important messages.

Setup:
1. Enable Gmail API: https://console.cloud.google.com/apis/library/gmail.googleapis.com
2. Create OAuth 2.0 credentials
3. Download credentials.json to .qwen/skills/watcher/credentials/
4. Run once to authorize: python gmail_watcher.py auth
"""

import os
import sys
import logging
from pathlib import Path
from datetime import datetime
from email import message_from_bytes
from base64 import urlsafe_b64decode

# Add parent directory to path for imports
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from base_watcher import BaseWatcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Try to import Google libraries (optional dependency)
try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False


class GmailWatcher(BaseWatcher):
    """Watches Gmail for new important/unread messages."""
    
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
    
    def __init__(self, vault_path: str, credentials_path: str = None):
        """
        Initialize the Gmail watcher.
        
        Args:
            vault_path: Path to the vault root directory
            credentials_path: Path to Google OAuth credentials JSON
        """
        super().__init__(vault_path, check_interval=120)  # 2 minutes
        self.credentials_path = Path(credentials_path) if credentials_path else None
        self.token_path = self.vault_path / '.qwen' / 'gmail_token.json'
        self.processed_ids = set()
        self.service = None
        
        if not GOOGLE_AVAILABLE:
            self.logger.warning('Google API libraries not installed. Run: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
    
    def load_state(self) -> dict:
        """Load processed message IDs."""
        state = super().load_state()
        self.processed_ids = set(state.get('processed_ids', []))
        return state
    
    def save_state(self):
        """Save processed message IDs."""
        super().save_state({'processed_ids': list(self.processed_ids)})
    
    def authenticate(self):
        """Run OAuth flow to authenticate with Gmail API."""
        if not GOOGLE_AVAILABLE:
            print('Google API libraries not installed.')
            print('Run: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
            return False
        
        creds = None
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(self.token_path, self.SCOPES)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.credentials_path:
                    print('Credentials file not found. Place credentials.json in .qwen/skills/watcher/credentials/')
                    return False
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_path, 'w') as token:
                token.write(creds.to_json())
        
        self.service = build('gmail', 'v1', credentials=creds)
        self.logger.info('Successfully authenticated with Gmail API')
        return True
    
    def _get_service(self):
        """Get or create Gmail API service."""
        if self.service:
            return self.service
        
        if not GOOGLE_AVAILABLE:
            return None
        
        creds = None
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(self.token_path, self.SCOPES)
        
        if creds and creds.valid:
            self.service = build('gmail', 'v1', credentials=creds)
            return self.service
        
        return None
    
    def check_for_updates(self) -> list:
        """Check Gmail for new unread/important messages."""
        service = self._get_service()
        if not service:
            return []
        
        try:
            # Search for unread messages (optionally filter by important)
            results = service.users().messages().list(
                userId='me',
                q='is:unread -in:chats',
                maxResults=10
            ).execute()
            
            messages = results.get('messages', [])
            new_messages = [m for m in messages if m['id'] not in self.processed_ids]
            
            return new_messages
            
        except Exception as e:
            self.logger.error(f'Error checking Gmail: {e}')
            return []
    
    def create_action_file(self, message: dict) -> Path:
        """
        Create an action file for a Gmail message.
        
        Args:
            message: Gmail message dict with 'id' key
            
        Returns:
            Path to the created action file
        """
        service = self._get_service()
        
        # Fetch full message
        msg = service.users().messages().get(
            userId='me',
            id=message['id'],
            format='full'
        ).execute()
        
        # Extract headers
        headers = {h['name']: h['value'] for h in msg['payload'].get('headers', [])}
        
        # Extract body
        body = self._extract_body(msg)
        
        # Generate filename
        subject = headers.get('Subject', 'No Subject')[:50].replace(' ', '_').replace('/', '_')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'EMAIL_{subject}_{timestamp}.md'
        
        content = f'''---
type: email
from: {headers.get('From', 'Unknown')}
to: {headers.get('To', 'Unknown')}
subject: {subject}
received: {datetime.now().isoformat()}
message_id: {message['id']}
priority: high
status: pending
---

# Email: {subject}

## Header Information
- **From:** {headers.get('From', 'Unknown')}
- **To:** {headers.get('To', 'Unknown')}
- **Date:** {headers.get('Date', 'Unknown')}
- **Received:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Email Content
{body}

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
- [ ] Create follow-up task

---
*Processed by Gmail Watcher*
'''
        
        action_path = self.needs_action / filename
        action_path.write_text(content, encoding='utf-8')
        
        self.processed_ids.add(message['id'])
        self.save_state()
        self.logger.info(f'Created action file for email: {subject}')
        
        return action_path
    
    def _extract_body(self, msg: dict) -> str:
        """Extract the body text from a Gmail message."""
        payload = msg.get('payload', {})
        parts = payload.get('parts', [])
        body_data = payload.get('body', {})
        
        # Try to get plain text body first
        if 'data' in body_data:
            decoded = urlsafe_b64decode(body_data['data']).decode('utf-8', errors='ignore')
            return decoded
        
        # Try parts
        for part in parts:
            if part.get('mimeType') == 'text/plain':
                if 'data' in part.get('body', {}):
                    decoded = urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
                    return decoded
        
        # Fallback to snippet
        return msg.get('snippet', '[No content available]')
    
    def run_once(self) -> list:
        """Run a single check iteration."""
        if not self._get_service():
            self.logger.warning('Gmail service not available. Run auth first.')
            return []
        return super().run_once()


def main():
    """CLI entry point."""
    import argparse
    
    # Get vault root (4 levels up from scripts/)
    VAULT_ROOT = Path(SCRIPT_DIR).parents[3]
    DEFAULT_CREDENTIALS = Path(SCRIPT_DIR) / 'credentials' / 'credentials.json'
    
    parser = argparse.ArgumentParser(description='Gmail Watcher')
    parser.add_argument('command', choices=['auth', 'poll', 'status', 'start'],
                        help='Command to run')
    parser.add_argument('--vault', type=str, default=str(VAULT_ROOT),
                        help='Vault root path')
    parser.add_argument('--credentials', type=str, default=str(DEFAULT_CREDENTIALS),
                        help='Path to Google OAuth credentials JSON')
    
    args = parser.parse_args()
    
    watcher = GmailWatcher(args.vault, args.credentials)
    
    if args.command == 'auth':
        print('Authenticating with Gmail API...')
        watcher.authenticate()
    elif args.command == 'poll':
        files = watcher.run_once()
        print(f'Found {len(files)} new email(s)')
        for f in files:
            print(f'  - {f}')
    elif args.command == 'status':
        print(f'Processed message IDs: {len(watcher.processed_ids)}')
        print(f'Credentials token: {watcher.token_path.exists()}')
        print(f'Google API available: {GOOGLE_AVAILABLE}')
    elif args.command == 'start':
        if not watcher.authenticate():
            print('Authentication failed. Run "auth" command first.')
            sys.exit(1)
        watcher.run()


if __name__ == '__main__':
    main()
