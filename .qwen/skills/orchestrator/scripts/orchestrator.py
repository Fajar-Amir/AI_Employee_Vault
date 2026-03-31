#!/usr/bin/env python3
"""
Orchestrator - Coordinates AI Employee actions and approval workflows
Monitors Approved folder and executes actions via MCP servers.
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from datetime import datetime

# Get vault root (4 levels up: scripts -> orchestrator -> skills -> .qwen -> vault)
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
VAULT_ROOT = Path(SCRIPT_DIR).parents[3]

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('orchestrator')

# Folder paths
PENDING_APPROVAL = VAULT_ROOT / "Pending_Approval"
APPROVED = VAULT_ROOT / "Approved"
REJECTED = VAULT_ROOT / "Rejected"
DONE = VAULT_ROOT / "Done"
ORCHESTRATOR_LOG = VAULT_ROOT / ".qwen" / "orchestrator_log.json"


class Orchestrator:
    """Orchestrates AI Employee actions and approval workflows."""

    def __init__(self, vault_path: str = str(VAULT_ROOT),
                 check_interval: int = 10,
                 dry_run: bool = False):
        self.vault_path = Path(vault_path)
        self.check_interval = check_interval
        self.dry_run = dry_run
        self.processed_files = set()
        self.load_state()

    def load_state(self):
        """Load orchestrator state."""
        if ORCHESTRATOR_LOG.exists():
            with open(ORCHESTRATOR_LOG, 'r') as f:
                state = json.load(f)
                self.processed_files = set(state.get('processed_files', []))

    def save_state(self):
        """Save orchestrator state."""
        state = {'processed_files': list(self.processed_files)}
        with open(ORCHESTRATOR_LOG, 'w') as f:
            json.dump(state, f, indent=2)

    def check_approved(self) -> list:
        """Check for new approved files."""
        if not APPROVED.exists():
            return []

        approved_files = []
        for f in APPROVED.glob("*.md"):
            if str(f) not in self.processed_files:
                approved_files.append(f)

        return approved_files

    def parse_approval_file(self, filepath: Path) -> dict:
        """Parse an approval file and extract action details."""
        content = filepath.read_text(encoding='utf-8')

        result = {
            'path': str(filepath),
            'filename': filepath.name,
            'action_type': None,
            'details': {}
        }

        # Parse frontmatter
        in_frontmatter = False
        for line in content.split('\n'):
            if line.strip() == '---':
                in_frontmatter = not in_frontmatter
                continue

            if in_frontmatter:
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    if key == 'action':
                        result['action_type'] = value
                    else:
                        result['details'][key] = value

        # Extract additional details from content
        result['content'] = content

        return result

    def execute_action(self, approval: dict) -> bool:
        """
        Execute an approved action.

        In a full implementation, this would:
        - Call MCP servers for the actual action
        - Log the execution
        - Handle errors

        Returns True if successful, False otherwise.
        """
        action_type = approval.get('action_type')

        if self.dry_run:
            logger.info(f"[DRY RUN] Would execute: {action_type}")
            return True

        logger.info(f"Executing action: {action_type}")

        # Action execution logic
        # In production, this would integrate with MCP servers

        if action_type == 'payment':
            return self._execute_payment(approval)
        elif action_type == 'email_send':
            return self._execute_email(approval)
        elif action_type == 'browser_action':
            return self._execute_browser(approval)
        else:
            logger.warning(f"Unknown action type: {action_type}")
            return False

    def _execute_payment(self, approval: dict) -> bool:
        """Execute a payment action."""
        details = approval.get('details', {})
        logger.info(f"Processing payment: {details.get('recipient')} - {details.get('amount')}")
        # In production: Call payment MCP server
        # For now: Log and mark as complete
        return True

    def _execute_email(self, approval: dict) -> bool:
        """Execute an email send action."""
        details = approval.get('details', {})
        logger.info(f"Sending email to: {details.get('to')}")
        # In production: Call email MCP server
        return True

    def _execute_browser(self, approval: dict) -> bool:
        """Execute a browser action."""
        details = approval.get('details', {})
        logger.info(f"Browser action: {details.get('action')} on {details.get('url')}")
        # In production: Call browser MCP server
        return True

    def mark_complete(self, approval: dict):
        """Mark an approval as complete by moving to Done."""
        source = Path(approval['path'])
        dest = DONE / source.name

        # Add completion timestamp
        content = source.read_text(encoding='utf-8')
        content += f"\n\n---\n*Completed: {datetime.now().isoformat()}*\n"

        dest.write_text(content, encoding='utf-8')
        source.unlink()

        self.processed_files.add(approval['path'])
        self.save_state()

        logger.info(f"Completed: {approval['filename']}")

    def run_once(self) -> dict:
        """Run a single orchestration cycle."""
        result = {
            'processed': [],
            'errors': []
        }

        approved_files = self.check_approved()

        for filepath in approved_files:
            try:
                approval = self.parse_approval_file(filepath)

                if self.execute_action(approval):
                    self.mark_complete(approval)
                    result['processed'].append(approval['filename'])
                else:
                    result['errors'].append(f"Failed to execute: {approval['filename']}")

            except Exception as e:
                logger.error(f"Error processing {filepath}: {e}")
                result['errors'].append(f"Error: {filepath.name} - {str(e)}")

        return result

    def run_continuous(self):
        """Run the orchestrator continuously."""
        logger.info(f"Starting Orchestrator (dry_run={self.dry_run})")
        logger.info(f"Check interval: {self.check_interval}s")
        logger.info(f"Monitoring: {APPROVED}")

        try:
            while True:
                result = self.run_once()

                if result['processed']:
                    logger.info(f"Processed: {', '.join(result['processed'])}")
                if result['errors']:
                    logger.error(f"Errors: {', '.join(result['errors'])}")

                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            logger.info("Orchestrator stopped by user")
        except Exception as e:
            logger.error(f"Orchestrator error: {e}")
            raise

    def get_status(self) -> dict:
        """Get orchestrator status."""
        pending = len(list(PENDING_APPROVAL.glob("*.md"))) if PENDING_APPROVAL.exists() else 0
        approved = len(self.check_approved())
        done = len(list(DONE.glob("*.md"))) if DONE.exists() else 0

        return {
            'pending': pending,
            'approved_ready': approved,
            'done': done,
            'processed_total': len(self.processed_files),
            'dry_run': self.dry_run
        }


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='AI Employee Orchestrator')
    parser.add_argument('command', choices=['start', 'run', 'status'],
                        help='Command to run')
    parser.add_argument('--vault', type=str, default=str(VAULT_ROOT),
                        help='Vault root path')
    parser.add_argument('--interval', type=int, default=10,
                        help='Check interval in seconds')
    parser.add_argument('--dry-run', action='store_true',
                        help='Run without executing actions')

    args = parser.parse_args()

    orchestrator = Orchestrator(
        args.vault,
        args.interval,
        args.dry_run
    )

    if args.command == 'start':
        orchestrator.run_continuous()

    elif args.command == 'run':
        result = orchestrator.run_once()
        print("Orchestration complete:")
        print(f"  Processed: {len(result['processed'])}")
        print(f"  Errors: {len(result['errors'])}")
        if result['processed']:
            for f in result['processed']:
                print(f"    - {f}")
        if result['errors']:
            for e in result['errors']:
                print(f"    - {e}")

    elif args.command == 'status':
        status = orchestrator.get_status()
        print("=== Orchestrator Status ===")
        print(f"Pending:        {status['pending']} request(s)")
        print(f"Approved Ready: {status['approved_ready']} file(s)")
        print(f"Done:           {status['done']} completed")
        print(f"Total Processed: {status['processed_total']}")
        print(f"Dry Run:        {status['dry_run']}")


if __name__ == '__main__':
    main()
