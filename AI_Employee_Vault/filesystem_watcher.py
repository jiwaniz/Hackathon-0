"""
File System Watcher - Monitors a folder for new files and creates action items
Place files in /Inbox and the watcher will move them to /Needs_Action with metadata
"""

import shutil
from pathlib import Path
from datetime import datetime
from base_watcher import BaseWatcher


class FileSystemWatcher(BaseWatcher):
    """Watch a folder for new files and process them"""

    def __init__(self, vault_path: str, check_interval: int = 10):
        super().__init__(vault_path, check_interval=check_interval)

        # Track which files we've already processed
        self.processed_files = set()
        self.inbox = self.vault_path / 'Inbox'

        # Ensure Inbox exists
        if not self.inbox.exists():
            self.inbox.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Created Inbox folder: {self.inbox}")

        self.logger.info(f"Watching: {self.inbox}")

    def check_for_updates(self) -> list:
        """
        Check /Inbox for new files

        Returns:
            List of Path objects for new files
        """
        new_files = []

        if not self.inbox.exists():
            return new_files

        # Look for all files in Inbox
        for file_path in self.inbox.glob('*'):
            # Skip folders and processed files
            if file_path.is_dir():
                continue

            file_key = str(file_path.resolve())

            if file_key not in self.processed_files:
                new_files.append(file_path)
                self.processed_files.add(file_key)

        return new_files

    def _generate_suggested_actions(self, file_path: Path, content: str = "") -> str:
        """
        Generate relevant suggested actions based on file content

        Args:
            file_path: Path to file
            content: File content (if readable)

        Returns:
            Formatted suggested actions as markdown
        """
        # Keywords mapping to suggested actions
        keyword_actions = {
            'invoice': ['Process invoice', 'Verify amounts', 'Send to accounting', 'Archive payment record'],
            'price': ['Search and document pricing', 'Compare with alternatives', 'Update cost analysis', 'Share findings'],
            'macbook': ['Research specifications', 'Compare models', 'Check availability', 'Document recommendations'],
            'payment': ['Process payment', 'Verify recipient', 'Update transaction log', 'Confirm receipt'],
            'email': ['Draft response', 'Verify recipient address', 'Schedule send', 'Archive conversation'],
            'meeting': ['Review notes', 'Schedule follow-up', 'Send summary to attendees', 'Update action items'],
            'contract': ['Review terms', 'Identify obligations', 'Get approval', 'Execute and file'],
            'report': ['Review findings', 'Verify data accuracy', 'Share with stakeholders', 'Archive report'],
            'budget': ['Verify amounts', 'Check approvals', 'Update tracking', 'Archive approval'],
            'deadline': ['Set reminder', 'Assign to team', 'Track progress', 'Update timeline'],
        }

        # Analyze content for keywords
        content_lower = (content + file_path.name).lower()
        detected_keywords = []

        for keyword, actions in keyword_actions.items():
            if keyword in content_lower:
                detected_keywords.append((keyword, actions))

        # Generate actions
        if detected_keywords:
            # Use the first matched keyword's actions
            _, actions = detected_keywords[0]
            suggested_actions = "\n".join([f"- [ ] {action}" for action in actions])
            return suggested_actions
        else:
            # Default generic actions
            return """- [ ] Review file content
- [ ] Determine next action
- [ ] Process and archive
- [ ] Delete if not needed"""

    def create_action_file(self, file_path: Path) -> Path:
        """
        Create action file in Needs_Action from dropped file

        Args:
            file_path: Path to file in Inbox

        Returns:
            Path to created action file in Needs_Action
        """
        try:
            # Read the dropped file
            file_size = file_path.stat().st_size
            file_type = file_path.suffix or 'unknown'

            # Create metadata markdown file
            action_filename = f'FILE_{file_path.name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'
            action_filepath = self.needs_action / action_filename

            # Determine file type and read content
            file_content_preview = ""
            file_content_for_analysis = ""

            if file_type in ['.txt', '.md', '.log']:
                # Text files - include content
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    file_content_for_analysis = content
                    file_content_preview = f"\n\n## File Content\n```\n{content[:500]}{'...' if len(content) > 500 else ''}\n```"
                except:
                    file_content_preview = "\n\n## File Content\n(Unable to read as text)"
            else:
                # Binary files - just metadata
                file_content_preview = f"\n\n## File Type\nBinary file ({file_type})"

            # Generate relevant suggested actions
            suggested_actions = self._generate_suggested_actions(file_path, file_content_for_analysis)

            # Create action markdown
            markdown_content = f"""---
type: file_drop
original_name: {file_path.name}
file_type: {file_type}
size_bytes: {file_size}
created: {datetime.now().isoformat()}
status: pending
approval_status: pending
approved_by: null
approved_at: null
---

## File Dropped
A new file has been detected in your Inbox.

### File Details
- **Name**: {file_path.name}
- **Type**: {file_type}
- **Size**: {file_size} bytes
- **Path**: {file_path}
{file_content_preview}

## Suggested Actions
{suggested_actions}

## Notes
Add any notes or context here.
"""

            # Write the action file
            action_filepath.write_text(markdown_content, encoding='utf-8')

            self.logger.info(f'Created action file for: {file_path.name}')

            # Update dashboard
            self.update_dashboard()

            return action_filepath

        except Exception as e:
            self.logger.error(f'Error processing file {file_path}: {e}', exc_info=True)
            raise


def main():
    """Run the file system watcher"""
    import sys

    # Get vault path from command line or use default
    if len(sys.argv) > 1:
        vault_path = sys.argv[1]
    else:
        # Default to current directory
        vault_path = str(Path.cwd())

    # Create and run watcher
    watcher = FileSystemWatcher(vault_path, check_interval=10)

    try:
        watcher.run()
    except KeyboardInterrupt:
        watcher.logger.info("Watcher stopped by user")
        sys.exit(0)


if __name__ == '__main__':
    main()
