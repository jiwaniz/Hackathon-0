# AI Employee - Bronze Tier Setup

## Project Structure

```
AI_Employee_Vault/
├── Dashboard.md              # Real-time summary of AI Employee status
├── Company_Handbook.md       # Rules of engagement and action thresholds
├── Business_Goals.md         # Revenue targets and key metrics
├── Inbox/                    # Drop files here for processing
├── Needs_Action/            # Files waiting for Claude to process
├── Plans/                   # Claude's plans and reasoning
├── Done/                    # Completed tasks
├── Logs/                    # Log files from watchers
├── base_watcher.py          # Abstract base class for all watchers
└── filesystem_watcher.py    # File system watcher implementation
```

## Quick Start

### 1. Install Dependencies
```bash
cd AI_Employee_Vault
pip install -r requirements.txt  # (will create this next)
```

### 2. Start the Watchers (Run in separate terminals)

**Terminal 1: File System Watcher** (monitors /Inbox/ for new files)
```bash
python filesystem_watcher.py "."
```

**Terminal 2: Approval Watcher** (detects approved files and moves to /Done/)
```bash
python approval_watcher.py "."
```

Or run both from the vault directory:
```bash
python filesystem_watcher.py "." &
python approval_watcher.py "."
```

**Dashboard automatically updates** when files are created or approved (no separate process needed)

### 3. Test the Workflow

**Step 1: Drop a file in Inbox/**
```bash
echo "Test invoice for approval" > Inbox/test_invoice.txt
```

**Step 2: Watch it appear in Needs_Action/**
```bash
ls Needs_Action/  # Should see FILE_test_invoice.txt_TIMESTAMP.md
```

**Step 3: Approve the file** (in Obsidian)
1. Open the file from `/Needs_Action/` in Obsidian
2. Edit the frontmatter and change:
   - `approval_status: pending` → `approval_status: approved`
3. Save the file

**Step 4: Watch it move to Done/**
```bash
ls Done/  # File should appear here automatically
```

**Expected result**: File automatically moves from `/Needs_Action/` → `/Done/` when approved

### 4. Open in Obsidian
1. Open Obsidian
2. Click "Open folder as vault"
3. Select: `E:\Zahra\PGD Data Sciences with AI\Agentic AI\Hackathon 0\AI_Employee_Vault`
4. View Dashboard.md to see real-time status
5. Watch `/Inbox/` and `/Needs_Action/` folders update in real-time

## Bronze Tier Workflow

```
1. User drops file in /Inbox/
   ↓
2. FileSystemWatcher detects (every 10 seconds)
   ↓
3. Creates action markdown in /Needs_Action/
   └─ File includes metadata, content preview, approval_status: pending
   ↓
4. Dashboard auto-updates with item count
   ↓
5. Human reviews in Obsidian and changes approval_status: approved
   ↓
6. ApprovalWatcher detects approved status (every 5 seconds)
   ↓
7. Moves file to /Done/ automatically + updates status: completed
   ↓
8. Dashboard reflects completed item
```

## Log Files

The watcher creates logs in `/Logs/FileSystemWatcher.log`:
```bash
tail -f "AI_Employee_Vault/Logs/FileSystemWatcher.log"
```

## Bronze Tier Completion Checklist

- [x] **Obsidian vault** with Dashboard.md and Company_Handbook.md
- [x] **FileSystemWatcher** monitors /Inbox/ and creates action files
- [x] **ApprovalWatcher** detects approved files and moves to /Done/
- [x] **DashboardUpdater** keeps Dashboard.md synchronized in real-time
- [x] **Human-in-the-loop** approval via Obsidian file editing
- [x] **Folder structure** with /Inbox, /Needs_Action, /Done, /Plans
- [ ] **Phase 2 (Silver Tier)**: Claude Code reads /Needs_Action/ and creates /Plans/
- [ ] **Phase 3 (Gold Tier)**: MCP servers for external actions

## Watcher Scripts Documentation

### FileSystemWatcher (`filesystem_watcher.py`)
- **Purpose**: Monitors `/Inbox/` for new files
- **Check Interval**: 10 seconds
- **Output**: Creates `.md` action files in `/Needs_Action/`
- **Dashboard Update**: Auto-updates Dashboard.md when files are detected
- **Fields Added**:
  - `approval_status: pending` - Track approval state
  - `approved_by: null` - Who approved it
  - `approved_at: null` - When it was approved

### ApprovalWatcher (`approval_watcher.py`)
- **Purpose**: Monitors `/Needs_Action/` for approved files
- **Check Interval**: 5 seconds
- **Detection**: Looks for `approval_status: approved` in frontmatter
- **Action**: Moves file to `/Done/` and updates metadata
- **Dashboard Update**: Auto-updates Dashboard.md when files are approved
- **Logs**: Records all approvals in ApprovalWatcher.log

### Dashboard Updates
- **Automatic**: Updated whenever FileSystemWatcher or ApprovalWatcher performs an action
- **No Separate Process**: Dashboard updates are built into the watchers
- **Tracks**:
  - Inbox count
  - Items awaiting action
  - Completed items
  - Recent activity

## Troubleshooting

**Watcher not detecting files?**
- Check `/Logs/FileSystemWatcher.log` for errors
- Verify file permissions on `/Inbox/` folder
- Try creating file with explicit path: `echo "test" > Inbox/test.txt`

**Files not moving to /Needs_Action/?**
- Ensure vault path is absolute and correct
- Check that `/Needs_Action/` folder exists
- Review watcher logs for exceptions

**Obsidian not showing updates in real-time?**
- Try refreshing the vault view (Ctrl+R or Cmd+R)
- Go to Settings → File recovery and enable auto-save

## Security Notes

- ✅ All actions logged to `/Logs/`
- ✅ No credentials stored in vault (use environment variables)
- ✅ Ready for human-in-the-loop approval workflow (Phase 4)

## Resources

- Watcher Template Base: `base_watcher.py`
- File System Implementation: `filesystem_watcher.py`
- Next: Build Agent Skill for Claude Code integration
