"""
Approval Watcher - Monitors Needs_Action for approved files and moves them to Done
When a file has approval_status: approved in its frontmatter, it gets moved to Done folder
"""

import re
import shutil
from pathlib import Path
from datetime import datetime
from base_watcher import BaseWatcher


class ApprovalWatcher(BaseWatcher):
    """Watch for approved action files and move them to Done"""

    def __init__(self, vault_path: str, check_interval: int = 5):
        super().__init__(vault_path, check_interval=check_interval)

        # Paths for workflow
        self.done = self.vault_path / 'Done'

        # Ensure Done folder exists
        if not self.done.exists():
            self.done.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Created Done folder: {self.done}")

        # Track which files we've already processed
        self.processed_approvals = set()

        self.logger.info(f"Watching: {self.needs_action}")
        self.logger.info(f"Will move approved files to: {self.done}")

    def check_for_updates(self) -> list:
        """
        Check /Needs_Action for approved files

        Returns:
            List of Path objects for approved files
        """
        approved_files = []

        if not self.needs_action.exists():
            return approved_files

        # Look for all markdown files in Needs_Action
        for file_path in self.needs_action.glob('*.md'):
            file_key = str(file_path.resolve())

            # Skip if already processed this approval
            if file_key in self.processed_approvals:
                continue

            # Check if file is approved
            if self._is_approved(file_path):
                approved_files.append(file_path)
                self.processed_approvals.add(file_key)

        return approved_files

    def _is_approved(self, file_path: Path) -> bool:
        """
        Check if a file has approval_status: approved in its frontmatter

        Args:
            file_path: Path to markdown file

        Returns:
            True if approved, False otherwise
        """
        try:
            content = file_path.read_text(encoding='utf-8')

            # Extract YAML frontmatter
            yaml_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
            if not yaml_match:
                return False

            frontmatter = yaml_match.group(1)

            # Look for approval_status: approved
            if re.search(r'approval_status:\s*approved', frontmatter, re.IGNORECASE):
                return True

            return False

        except Exception as e:
            self.logger.error(f'Error checking approval status in {file_path}: {e}')
            return False

    def create_action_file(self, file_path: Path) -> Path:
        """
        Move approved file to Done folder and update its metadata

        Args:
            file_path: Path to approved file in Needs_Action

        Returns:
            Path to moved file in Done folder
        """
        try:
            # Read original content
            content = file_path.read_text(encoding='utf-8')

            # Update frontmatter with completion info
            now = datetime.now().isoformat()
            updated_content = re.sub(
                r'(approval_status:\s*approved)',
                f'\\1\nstatus: completed\ncompleted_at: {now}',
                content
            )

            # Create new filename in Done folder
            done_filename = file_path.name
            done_filepath = self.done / done_filename

            # Write updated content to Done folder
            done_filepath.write_text(updated_content, encoding='utf-8')

            # Remove from Needs_Action
            file_path.unlink()

            self.logger.info(f'Moved approved file to Done: {done_filename}')

            # Update dashboard
            self.update_dashboard()

            return done_filepath

        except Exception as e:
            self.logger.error(f'Error moving file {file_path}: {e}', exc_info=True)
            raise


def main():
    """Run the approval watcher"""
    import sys

    # Get vault path from command line or use default
    if len(sys.argv) > 1:
        vault_path = sys.argv[1]
    else:
        # Default to current directory
        vault_path = str(Path.cwd())

    # Create and run watcher
    watcher = ApprovalWatcher(vault_path, check_interval=5)

    try:
        watcher.run()
    except KeyboardInterrupt:
        watcher.logger.info("Approval watcher stopped by user")
        sys.exit(0)


if __name__ == '__main__':
    main()
