"""
Base Watcher Template - Abstract class for all watchers
All watchers inherit from this and implement check_for_updates() and create_action_file()
"""

import time
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime


class BaseWatcher(ABC):
    """Abstract base class for all watchers"""

    def __init__(self, vault_path: str, check_interval: int = 60):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.check_interval = check_interval

        # Set up logging
        self.logger = self._setup_logger()

        # Verify vault exists
        if not self.vault_path.exists():
            raise ValueError(f"Vault path does not exist: {self.vault_path}")

        if not self.needs_action.exists():
            self.needs_action.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Created Needs_Action folder: {self.needs_action}")

    def _setup_logger(self) -> logging.Logger:
        """Set up logging to console and file"""
        logger = logging.getLogger(self.__class__.__name__)

        if not logger.handlers:
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)

            # File handler
            log_file = self.vault_path / 'Logs' / f'{self.__class__.__name__}.log'
            log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)

            # Formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(formatter)
            file_handler.setFormatter(formatter)

            logger.addHandler(console_handler)
            logger.addHandler(file_handler)
            logger.setLevel(logging.DEBUG)

        return logger

    @abstractmethod
    def check_for_updates(self) -> list:
        """
        Check for new items to process

        Returns:
            List of items (format depends on implementation)
        """
        pass

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """
        Create .md file in Needs_Action folder

        Args:
            item: Item to process (format depends on implementation)

        Returns:
            Path to created file
        """
        pass

    def update_dashboard(self):
        """Update Dashboard.md with current vault state"""
        try:
            import re
            from datetime import datetime

            # Get counts from key folders
            inbox = self.vault_path / 'Inbox'
            done = self.vault_path / 'Done'
            plans = self.vault_path / 'Plans'

            inbox_count = len(list(inbox.glob('*'))) if inbox.exists() else 0
            needs_action_count = len(list(self.needs_action.glob('*.md'))) if self.needs_action.exists() else 0
            done_count = len(list(done.glob('*.md'))) if done.exists() else 0
            plans_count = len(list(plans.glob('*.md'))) if plans.exists() else 0

            # Get recent activity from Done folder
            recent_activity = "*(No activity yet)*"
            if done.exists():
                done_files = sorted(done.glob('*.md'), key=lambda x: x.stat().st_mtime, reverse=True)
                if done_files:
                    recent = []
                    for file_path in done_files[:5]:
                        try:
                            content = file_path.read_text(encoding='utf-8')
                            original = re.search(r'original_name:\s*([^\n]+)', content)
                            original_name = original.group(1) if original else file_path.name
                            completed_at = re.search(r'completed_at:\s*([^\n]+)', content)
                            if completed_at:
                                time_str = completed_at.group(1)
                                try:
                                    dt = datetime.fromisoformat(time_str)
                                    time_display = dt.strftime('%Y-%m-%d %H:%M')
                                except:
                                    time_display = time_str
                            else:
                                time_display = datetime.fromtimestamp(file_path.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
                            recent.append(f"- [{time_display}] ✓ {original_name}")
                        except:
                            pass
                    if recent:
                        recent_activity = "\n".join(recent)

            # Build dashboard content
            dashboard_content = f"""# AI Employee Dashboard

**Last Updated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Status Overview
- Inbox items: {inbox_count}
- Items awaiting action: {needs_action_count}
- Completed today: {done_count}
- Active plans: {plans_count}

## Quick Stats
- Weekly revenue: $0
- Active projects: {plans_count}
- Pending approvals: {needs_action_count}

## Recent Activity
{recent_activity}

## Workflow Status
### Inbox → Needs_Action → Approved → Done

**Current Pipeline:**
- {inbox_count} file(s) awaiting processing
- {needs_action_count} action(s) awaiting approval
- {done_count} completed action(s) this session

## How to Approve
1. Open a file in `/Needs_Action/`
2. Edit the frontmatter and change `approval_status: pending` to `approval_status: approved`
3. Save the file
4. The Approval Watcher will automatically move it to `/Done/`

## Active Watchers
- ✅ FileSystemWatcher: Monitors /Inbox/ for new files
- ✅ ApprovalWatcher: Detects approved files and moves to /Done/

---
*Dashboard auto-updated by AI Employee v0.1 (Bronze Tier)*
"""

            # Write dashboard
            dashboard_path = self.vault_path / 'Dashboard.md'
            dashboard_path.write_text(dashboard_content, encoding='utf-8')

            self.logger.debug('Dashboard updated')

        except Exception as e:
            self.logger.error(f'Error updating dashboard: {e}', exc_info=True)

    def run(self):
        """Main loop - continuously watch for updates"""
        self.logger.info(f'Starting {self.__class__.__name__}')
        self.logger.info(f'Check interval: {self.check_interval}s')
        self.logger.info(f'Monitoring: {self.vault_path}')

        iteration = 0
        while True:
            try:
                iteration += 1
                self.logger.debug(f'Check iteration #{iteration}')

                items = self.check_for_updates()

                if items:
                    self.logger.info(f'Found {len(items)} new items')
                    for item in items:
                        try:
                            created_file = self.create_action_file(item)
                            self.logger.info(f'Created action file: {created_file}')
                        except Exception as e:
                            self.logger.error(f'Failed to create action file for {item}: {e}')
                else:
                    self.logger.debug('No new items')

                time.sleep(self.check_interval)

            except Exception as e:
                self.logger.error(f'Error in main loop: {e}', exc_info=True)
                time.sleep(self.check_interval)
