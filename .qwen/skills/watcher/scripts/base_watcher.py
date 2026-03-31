#!/usr/bin/env python3
"""
Base Watcher - Abstract base class for all watcher implementations
Provides the core pattern for AI Employee sensory systems.
"""

import time
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


class BaseWatcher(ABC):
    """Abstract base class for all watcher implementations."""
    
    def __init__(self, vault_path: str, check_interval: int = 60):
        """
        Initialize the base watcher.
        
        Args:
            vault_path: Path to the vault root directory
            check_interval: Seconds between checks
        """
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.inbox = self.vault_path / 'Inbox'
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)
        self.state_file = self.vault_path / '.qwen' / f'{self.__class__.__name__.lower()}_state.json'
        
        # Ensure directories exist
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.inbox.mkdir(parents=True, exist_ok=True)
        
    @abstractmethod
    def check_for_updates(self) -> list:
        """
        Check for new items to process.
        
        Returns:
            List of new items to process
        """
        pass
    
    @abstractmethod
    def create_action_file(self, item) -> Path:
        """
        Create a .md file in Needs_Action folder for the item.
        
        Args:
            item: The item to create an action file for
            
        Returns:
            Path to the created file
        """
        pass
    
    def load_state(self) -> dict:
        """Load persisted state from file."""
        if self.state_file.exists():
            with open(self.state_file, 'r') as f:
                return json.load(f)
        return {}
    
    def save_state(self, state: dict):
        """Save state to file."""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)
    
    def create_inbox_file(self, item, filename: str, content: str) -> Path:
        """
        Create a file in Inbox (alternative to Needs_Action).
        
        Args:
            item: The item metadata
            filename: Name for the file
            content: Markdown content
            
        Returns:
            Path to the created file
        """
        filepath = self.inbox / filename
        filepath.write_text(content, encoding='utf-8')
        self.logger.info(f"Created inbox file: {filepath}")
        return filepath
    
    def run(self):
        """Main run loop for the watcher."""
        self.logger.info(f'Starting {self.__class__.__name__}')
        self.logger.info(f'Vault path: {self.vault_path}')
        self.logger.info(f'Check interval: {self.check_interval}s')
        
        while True:
            try:
                items = self.check_for_updates()
                if items:
                    self.logger.info(f'Found {len(items)} new item(s)')
                    for item in items:
                        try:
                            self.create_action_file(item)
                        except Exception as e:
                            self.logger.error(f'Error creating action file: {e}')
            except Exception as e:
                self.logger.error(f'Error in check loop: {e}')
            
            time.sleep(self.check_interval)
    
    def run_once(self) -> list:
        """
        Run a single check iteration.
        
        Returns:
            List of created file paths
        """
        created_files = []
        items = self.check_for_updates()
        for item in items:
            filepath = self.create_action_file(item)
            created_files.append(filepath)
        return created_files
