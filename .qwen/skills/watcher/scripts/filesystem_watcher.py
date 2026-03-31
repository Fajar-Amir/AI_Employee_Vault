#!/usr/bin/env python3
"""
File System Watcher - Monitors a drop folder for new files
Uses watchdog for efficient file system event monitoring.
"""

import os
import sys
import time
import logging
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent

# Add parent directory to path for imports
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from base_watcher import BaseWatcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


class DropFolderHandler(FileSystemEventHandler):
    """Handler for file system events in the drop folder."""
    
    def __init__(self, watcher: 'FileSystemWatcher'):
        self.watcher = watcher
        self.logger = logging.getLogger(self.__class__.__name__)
        
    def on_created(self, event):
        """Handle file creation events."""
        if isinstance(event, FileCreatedEvent) and not event.is_directory:
            source = Path(event.src_path)
            # Ignore temporary files
            if source.suffix in ['.tmp', '.swp', '~']:
                return
            self.watcher.process_file(source)


class FileSystemWatcher(BaseWatcher):
    """Watches a folder for new files and creates action files."""
    
    def __init__(self, vault_path: str, drop_folder: str = None):
        """
        Initialize the file system watcher.
        
        Args:
            vault_path: Path to the vault root directory
            drop_folder: Path to the folder to watch (default: Inbox)
        """
        super().__init__(vault_path, check_interval=1)  # 1s for real-time
        self.drop_folder = Path(drop_folder) if drop_folder else self.inbox
        self.processed_files = set()
        self.observer = None
        
    def load_state(self) -> dict:
        """Load processed file state."""
        state = super().load_state()
        self.processed_files = set(state.get('processed_files', []))
        return state
    
    def save_state(self):
        """Save processed file state."""
        super().save_state({'processed_files': list(self.processed_files)})
    
    def check_for_updates(self) -> list:
        """
        Check drop folder for new files.
        Returns list of new file paths.
        """
        if not self.drop_folder.exists():
            self.drop_folder.mkdir(parents=True, exist_ok=True)
            return []
        
        new_files = []
        for file_path in self.drop_folder.iterdir():
            if file_path.is_file() and str(file_path) not in self.processed_files:
                # Skip hidden and temporary files
                if file_path.name.startswith('.') or file_path.suffix in ['.tmp', '.swp']:
                    continue
                new_files.append(file_path)
        
        return new_files
    
    def process_file(self, source: Path):
        """
        Process a newly detected file.
        
        Args:
            source: Path to the source file
        """
        try:
            self.create_action_file(source)
        except Exception as e:
            self.logger.error(f'Error processing file {source}: {e}')
    
    def create_action_file(self, source: Path) -> Path:
        """
        Create an action file for a dropped file.
        
        Args:
            source: Path to the source file
            
        Returns:
            Path to the created action file
        """
        # Generate unique filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        action_filename = f'FILE_DROP_{source.stem}_{timestamp}.md'
        action_path = self.needs_action / action_filename
        
        # Get file info
        file_size = source.stat().st_size
        file_modified = datetime.fromtimestamp(source.stat().st_mtime).isoformat()
        
        content = f'''---
type: file_drop
original_name: {source.name}
original_path: {source.absolute()}
size: {file_size}
received: {datetime.now().isoformat()}
modified: {file_modified}
status: pending
---

# File Drop: {source.name}

A new file has been dropped for processing.

## File Details
- **Original Name:** {source.name}
- **Size:** {self._format_size(file_size)}
- **Received:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Content Preview
```
{self._read_preview(source)}
```

## Suggested Actions
- [ ] Review file content
- [ ] Process and categorize
- [ ] Move to appropriate location
- [ ] Archive if needed
'''
        
        action_path.write_text(content, encoding='utf-8')
        self.processed_files.add(str(source))
        self.save_state()
        self.logger.info(f'Created action file: {action_path}')
        
        return action_path
    
    def _format_size(self, size: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f'{size:.2f} {unit}'
            size /= 1024
        return f'{size:.2f} TB'
    
    def _read_preview(self, source: Path, max_lines: int = 20) -> str:
        """Read a preview of the file content."""
        try:
            # Only read text files
            text_extensions = {'.txt', '.md', '.py', '.js', '.ts', '.json', '.csv', '.log', '.xml', '.yaml', '.yml'}
            if source.suffix.lower() not in text_extensions:
                return '[Binary file - preview not available]'
            
            with open(source, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()[:max_lines]
                preview = ''.join(lines)
                if len(lines) >= max_lines:
                    preview += '\n... (truncated)'
                return preview
        except Exception as e:
            return f'[Error reading file: {e}]'
    
    def start_observer(self):
        """Start the watchdog observer for real-time monitoring."""
        self.observer = Observer()
        handler = DropFolderHandler(self)
        self.observer.schedule(handler, str(self.drop_folder), recursive=False)
        self.observer.start()
        self.logger.info(f'Observer started on {self.drop_folder}')
    
    def stop_observer(self):
        """Stop the watchdog observer."""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.logger.info('Observer stopped')
    
    def run_realtime(self):
        """Run with real-time file system monitoring."""
        self.logger.info(f'Starting FileSystemWatcher (real-time mode)')
        self.logger.info(f'Drop folder: {self.drop_folder}')
        
        self.start_observer()
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info('Watcher interrupted')
        finally:
            self.stop_observer()


def main():
    """CLI entry point."""
    import argparse

    # Get vault root (4 levels up from scripts/)
    VAULT_ROOT = Path(SCRIPT_DIR).parents[3]

    parser = argparse.ArgumentParser(description='File System Watcher')
    parser.add_argument('command', choices=['start', 'poll', 'status'], 
                        help='Command to run')
    parser.add_argument('--drop-folder', type=str, default=None,
                        help='Folder to watch (default: Inbox)')
    parser.add_argument('--vault', type=str, default=str(VAULT_ROOT),
                        help='Vault root path')
    
    args = parser.parse_args()
    
    watcher = FileSystemWatcher(args.vault, args.drop_folder)
    
    if args.command == 'start':
        watcher.run_realtime()
    elif args.command == 'poll':
        files = watcher.run_once()
        print(f'Found {len(files)} new file(s)')
        for f in files:
            print(f'  - {f}')
    elif args.command == 'status':
        state = watcher.load_state()
        print(f'Processed files: {len(watcher.processed_files)}')
        print(f'Drop folder: {watcher.drop_folder}')
        print(f'Inbox: {len(list(watcher.inbox.iterdir()))} file(s)')
        print(f'Needs_Action: {len(list(watcher.needs_action.iterdir()))} file(s)')


if __name__ == '__main__':
    main()
