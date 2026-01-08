# Gmail Cleanup Assistant

AI-powered assistant for cleaning up and managing your Gmail inbox.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set up API keys (see setup guide below)
export ANTHROPIC_API_KEY='your-api-key'

# Safe mode - only label emails, no deletion
python main.py

# Auto-delete mode - label and delete garbage emails
python main.py --delete

# Process more emails
python main.py --max 100
```

## Setup Guide

Follow these steps to test the Gmail connection:

### Step 1: Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs the Google Gmail API client libraries.

### Step 2: Create Google Cloud Project and Enable Gmail API

1. **Go to Google Cloud Console**
   - Visit: https://console.cloud.google.com/

2. **Create a new project**
   - Click the project dropdown at the top
   - Click "NEW PROJECT"
   - Name it (e.g., "Gmail Cleanup")
   - Click "CREATE"

3. **Enable Gmail API**
   - In the left sidebar, go to "APIs & Services" → "Library"
   - Search for "Gmail API"
   - Click on it and press "ENABLE"

### Step 3: Create OAuth 2.0 Credentials

1. **Configure OAuth Consent Screen** (first time only)
   - Go to "APIs & Services" → "OAuth consent screen"
   - Select "External" (unless you have Google Workspace)
   - Click "CREATE"
   - Fill in:
     - App name: "Gmail Cleanup Assistant"
     - User support email: your email
     - Developer contact: your email
   - Click "SAVE AND CONTINUE"
   - Skip scopes, test users sections (click "SAVE AND CONTINUE")
   - Click "BACK TO DASHBOARD"

2. **Create OAuth Client ID**
   - Go to "APIs & Services" → "Credentials"
   - Click "CREATE CREDENTIALS" → "OAuth client ID"
   - Application type: "Desktop app"
   - Name: "Gmail Cleanup Desktop Client"
   - Click "CREATE"

3. **Download Credentials**
   - Click the download icon (⬇) next to your newly created OAuth client
   - Save the file as `credentials.json` in this project directory

### Step 4: Test the Connection

```bash
python main.py
```

**What will happen:**

1. A browser window will open automatically
2. You'll see a Google sign-in page
3. Choose your Gmail account
4. You may see a warning "Google hasn't verified this app" - this is normal
   - Click "Advanced" → "Go to Gmail Cleanup Assistant (unsafe)"
5. Review permissions and click "Continue"
6. You should see "The authentication flow has completed"
7. Return to your terminal - you should see:

```
==================================================
Gmail Cleanup Assistant
==================================================
Authentication successful!

✓ Successfully connected to Gmail!
  Email: your-email@gmail.com
  Total messages: XXXX
  Total threads: XXXX

Ready to start cleanup operations!
```

### Step 5: Verify Token was Saved

After successful authentication, you'll see a `token.pickle` file created:

```bash
ls -la
```

This token will be used for future runs so you don't need to authenticate again.

## Troubleshooting

### "credentials.json not found"
- Make sure you downloaded the OAuth credentials from Google Cloud Console
- Verify the file is named exactly `credentials.json` (not `credentials (1).json` or `client_secret_xxx.json`)
- Check it's in the same directory as `main.py`

### "Access blocked: Gmail Cleanup Assistant has not completed the Google verification process"
- This happens if your app is not verified
- Solution: Click "Advanced" → "Go to Gmail Cleanup Assistant (unsafe)"
- This is safe because you created the app yourself

### Browser doesn't open automatically
- The script will print a URL
- Copy and paste the URL into your browser manually

### "invalid_grant" or token errors
- Delete `token.pickle` file
- Run `python main.py` again to re-authenticate

## Files

- `main.py` - Main application entry point
- `credentials.json` - OAuth credentials (not included, you must create)
- `token.pickle` - Saved authentication token (auto-generated)
- `requirements.txt` - Python dependencies

## Features

- Connects to Gmail using official Google API
- OAuth2 authentication with token persistence
- Lists all emails from inbox with pagination
- AI-powered email categorization using Claude
- Automatic label creation and application in Gmail

## AI-Powered Email Cleanup

The assistant uses Claude API to identify garbage emails that can be safely deleted.

### Focus: Aggressive Garbage Detection

This tool is designed for **inbox cleanup**, not organization. Claude is instructed to:
- **Mark most emails as "Garbage"** - promotions, newsletters, social media, spam
- **Only keep important emails** - personal correspondence, financial documents, work emails
- **Help you delete** garbage emails safely

### How it Works:

1. **Fetches emails** from your Gmail inbox
2. **Extracts key information** (subject, sender, preview)
3. **Sends to Claude API** with instructions to identify garbage
4. **Claude categorizes** emails as "Garbage" or important categories
5. **Creates labels** in Gmail ("Garbage", plus a few categories for important emails)
6. **Applies labels** to your emails automatically
7. **Offers to delete** all "Garbage" emails (moved to Trash, recoverable for 30 days)

### Setup for AI Labeling:

1. **Get Anthropic API Key**
   - Visit: https://console.anthropic.com/
   - Sign up or log in
   - Go to "API Keys" section
   - Create a new API key
   - Copy the key

2. **Set Environment Variable**
   ```bash
   export ANTHROPIC_API_KEY='your-api-key-here'
   ```

   Or add to your `~/.bashrc` or `~/.zshrc`:
   ```bash
   echo 'export ANTHROPIC_API_KEY="your-api-key-here"' >> ~/.bashrc
   source ~/.bashrc
   ```

3. **Install Updated Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the AI Labeling**

   **Safe Mode (default - only labels, no deletion):**
   ```bash
   python main.py
   ```

   **Auto-Delete Mode (labels + deletes garbage):**
   ```bash
   python main.py --delete
   ```

   **See all options:**
   ```bash
   python main.py --help
   ```

### Example Output (Safe Mode - Default):

```bash
$ python main.py
==================================================
Gmail Cleanup Assistant with AI Labeling
MODE: Label Only (Safe Mode)
==================================================

✓ Successfully connected to Gmail!
  Email: your-email@gmail.com
  Total messages: 5432

Fetching messages from inbox...
✓ Total messages fetched: 50

Extracting data from 50 emails...
✓ Extracted data from 50 emails

Sending emails to Claude for categorization...
✓ Received categorization for 50 emails

Category distribution:
  🗑️  Garbage: 42 emails (can be safely deleted)
  ✓  Important - Finance: 5 emails (keep)
  ✓  Important - Work: 2 emails (keep)
  ✓  Personal: 1 emails (keep)

  💡 84.0% of emails marked as garbage

Applying labels to messages...

Ensuring 4 labels exist...
  Created new label: Garbage
  Created new label: Important - Finance
  Created new label: Important - Work
  Created new label: Personal

Applying labels to 50 messages...
✓ Successfully labeled 50/50 messages

==================================================
Cleanup Options
==================================================

⚠️  Found 42 emails marked as Garbage
  (Use --delete flag to automatically delete garbage emails)
  Skipping deletion - emails are labeled only.

==================================================
Summary
==================================================
Total emails processed: 50
Successfully labeled: 50
Garbage emails deleted: 0

💡 Tip: 42 garbage emails are labeled but not deleted.
   Run with --delete flag to automatically remove them.

Check your Gmail to see the results!
==================================================
```

### Example Output (Auto-Delete Mode):

```bash
$ python main.py --delete
==================================================
Gmail Cleanup Assistant with AI Labeling
MODE: Label + Auto-Delete Garbage
==================================================

[... same output as above ...]

==================================================
Cleanup Options
==================================================

⚠️  Found 42 emails marked as Garbage
  Auto-delete mode: deleting without confirmation...
  Emails will be moved to Trash (can be recovered within 30 days)

Deleting 42 emails...
✓ Successfully deleted 42/42 garbage emails
  (Emails are in Trash and can be recovered within 30 days)

==================================================
Summary
==================================================
Total emails processed: 50
Successfully labeled: 50
Garbage emails deleted: 42

Check your Gmail to see the results!
==================================================
```

### What Claude Considers "Garbage":

Claude is instructed to mark as **Garbage**:
- ❌ Promotional emails and marketing
- ❌ Newsletters and subscriptions
- ❌ Social media notifications (Twitter, Facebook, LinkedIn, etc.)
- ❌ Spam and junk mail
- ❌ Shopping promotions and deals
- ❌ Automated notifications from services
- ❌ Any mass-sent emails

Claude will **Keep** and categorize:
- ✅ Personal correspondence from real people
- ✅ Important financial documents (bills, statements, actual receipts)
- ✅ Work-related communications
- ✅ Legal or government documents
- ✅ Critical account notifications (password resets, security alerts)

### Safety:

- **Emails are moved to Trash, not permanently deleted**
- **You have 30 days to recover** any email from Trash
- **Review the category distribution** before confirming deletion
- **Start with a small batch** (50 emails) to verify accuracy
- **You can always cancel** when prompted to delete

## Command-Line Options

```bash
python main.py [OPTIONS]
```

**Available Options:**

| Option | Description | Default |
|--------|-------------|---------|
| `--delete` | Automatically delete emails marked as Garbage | Off (safe mode) |
| `--max N` | Maximum number of emails to process | 50 |
| `--help` | Show help message | - |

**Usage Examples:**

```bash
# Safe mode: only label, don't delete (DEFAULT)
python main.py

# Process 100 emails in safe mode
python main.py --max 100

# Label and delete garbage from 50 emails
python main.py --delete

# Process 200 emails and auto-delete garbage
python main.py --delete --max 200

# Process ALL emails (use with caution - costs API credits)
python main.py --max 99999
```

### Cost Estimate:

- Processing 50 emails: ~$0.01 - $0.02 per run
- Processing 500 emails: ~$0.10 - $0.20 per run
- Processing 5000 emails: ~$1.00 - $2.00 per run

(Actual cost depends on email content length)
