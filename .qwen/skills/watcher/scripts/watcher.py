#!/usr/bin/env python3
"""
Watcher Launcher - Unified entry point for all watchers
Provides a consistent CLI interface for running different watcher types.
"""

import os
import sys
import logging
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, SCRIPT_DIR)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Get vault root (4 levels up from scripts/: scripts -> watcher -> skills -> .qwen -> vault)
VAULT_ROOT = Path(SCRIPT_DIR).parents[3]


def get_watcher(watcher_type: str, vault_path: str = str(VAULT_ROOT), **kwargs):
    """
    Factory function to create watcher instances.
    
    Args:
        watcher_type: Type of watcher (filesystem, gmail, whatsapp)
        vault_path: Path to vault root
        **kwargs: Additional watcher-specific arguments
        
    Returns:
        Watcher instance
    """
    if watcher_type == 'filesystem':
        from filesystem_watcher import FileSystemWatcher
        return FileSystemWatcher(vault_path, kwargs.get('drop_folder'))
    
    elif watcher_type == 'gmail':
        from gmail_watcher import GmailWatcher
        return GmailWatcher(vault_path, kwargs.get('credentials_path'))
    
    elif watcher_type == 'whatsapp':
        from whatsapp_watcher import WhatsAppWatcher
        return WhatsAppWatcher(
            vault_path,
            kwargs.get('session_path'),
            kwargs.get('keywords'),
            kwargs.get('interval', 60)
        )
    
    else:
        raise ValueError(f'Unknown watcher type: {watcher_type}')


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='AI Employee Watcher - Monitor inputs for the vault',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python watcher.py filesystem start
  python watcher.py filesystem poll
  python watcher.py gmail auth
  python watcher.py gmail poll
  python watcher.py whatsapp session
  python watcher.py whatsapp poll --keywords urgent invoice payment
        '''
    )
    
    parser.add_argument('watcher_type', choices=['filesystem', 'gmail', 'whatsapp'],
                        help='Type of watcher to run')
    parser.add_argument('command', choices=['start', 'poll', 'status', 'auth', 'session'],
                        help='Command to run')
    parser.add_argument('--vault', type=str, default=str(VAULT_ROOT),
                        help='Vault root path')
    parser.add_argument('--drop-folder', type=str, default=None,
                        help='Folder to watch (filesystem watcher)')
    parser.add_argument('--credentials', type=str, default=None,
                        help='Path to OAuth credentials (gmail watcher)')
    parser.add_argument('--session', type=str, default=None,
                        help='Path to browser session (whatsapp watcher)')
    parser.add_argument('--keywords', type=str, nargs='+', default=None,
                        help='Keywords to watch for (whatsapp watcher)')
    parser.add_argument('--interval', type=int, default=60,
                        help='Check interval in seconds')
    
    args = parser.parse_args()
    
    try:
        watcher = get_watcher(
            args.watcher_type,
            args.vault,
            drop_folder=args.drop_folder,
            credentials_path=args.credentials,
            session_path=args.session,
            keywords=args.keywords,
            interval=args.interval
        )
        
        if args.command == 'start':
            print(f'Starting {args.watcher_type} watcher...')
            if args.watcher_type == 'filesystem':
                watcher.run_realtime()
            elif args.watcher_type == 'gmail':
                if not watcher.authenticate():
                    print('Authentication failed. Run "auth" command first.')
                    sys.exit(1)
                watcher.run()
            elif args.watcher_type == 'whatsapp':
                session_path = args.session or (Path(args.vault) / '.qwen' / 'whatsapp_session')
                if not session_path.exists():
                    print('Session not found. Run "session" command first.')
                    sys.exit(1)
                watcher.run()
        
        elif args.command == 'poll':
            files = watcher.run_once()
            print(f'Found {len(files)} new item(s)')
            for f in files:
                print(f'  - {f.name}')
        
        elif args.command == 'status':
            print(f'=== {args.watcher_type.upper()} Watcher Status ===')
            print(f'Vault: {args.vault}')
            
            if args.watcher_type == 'filesystem':
                state = watcher.load_state()
                print(f'Processed files: {len(watcher.processed_files)}')
                print(f'Drop folder: {watcher.drop_folder}')
            
            elif args.watcher_type == 'gmail':
                from gmail_watcher import GOOGLE_AVAILABLE
                print(f'Processed messages: {len(watcher.processed_ids)}')
                print(f'Token exists: {watcher.token_path.exists()}')
                print(f'Google API available: {GOOGLE_AVAILABLE}')
            
            elif args.watcher_type == 'whatsapp':
                from whatsapp_watcher import PLAYWRIGHT_AVAILABLE
                session_path = args.session or (Path(args.vault) / '.qwen' / 'whatsapp_session')
                print(f'Processed chats: {len(watcher.processed_chats)}')
                print(f'Session exists: {Path(session_path).exists()}')
                print(f'Playwright available: {PLAYWRIGHT_AVAILABLE}')
                print(f'Keywords: {", ".join(watcher.keywords)}')
            
            print(f'\nInbox: {len(list(watcher.inbox.iterdir()))} file(s)')
            print(f'Needs_Action: {len(list(watcher.needs_action.iterdir()))} file(s)')
        
        elif args.command == 'auth':
            if args.watcher_type == 'gmail':
                print('Authenticating with Gmail API...')
                watcher.authenticate()
            else:
                print(f'Auth command not applicable for {args.watcher_type} watcher')
        
        elif args.command == 'session':
            if args.watcher_type == 'whatsapp':
                print('Creating WhatsApp session...')
                watcher.create_session()
            else:
                print(f'Session command not applicable for {args.watcher_type} watcher')
    
    except Exception as e:
        logging.error(f'Error: {e}')
        sys.exit(1)


if __name__ == '__main__':
    main()
