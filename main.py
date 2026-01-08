#!/usr/bin/env python3
"""
Gmail Cleanup Assistant
A tool to help clean up and manage Gmail inbox using AI
"""

import os
import pickle
import json
import argparse
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from anthropic import Anthropic

# Gmail API scopes - modify as needed
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

# Token storage file
TOKEN_FILE = 'token.pickle'
CREDENTIALS_FILE = 'credentials.json'


def get_gmail_service():
    """
    Authenticate and return Gmail API service instance.

    Returns:
        service: Gmail API service object
    """
    creds = None

    # Load existing token if available
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)

    # If no valid credentials, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing access token...")
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                raise FileNotFoundError(
                    f"'{CREDENTIALS_FILE}' not found. "
                    "Please download it from Google Cloud Console."
                )

            print("Starting authentication flow...")
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save credentials for next run
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
        print("Authentication successful!")

    try:
        service = build('gmail', 'v1', credentials=creds)
        return service
    except HttpError as error:
        print(f"An error occurred: {error}")
        raise


def test_connection(service):
    """
    Test the Gmail API connection by fetching user profile.

    Args:
        service: Gmail API service object
    """
    try:
        profile = service.users().getProfile(userId='me').execute()
        print(f"\n✓ Successfully connected to Gmail!")
        print(f"  Email: {profile['emailAddress']}")
        print(f"  Total messages: {profile['messagesTotal']}")
        print(f"  Total threads: {profile['threadsTotal']}")
        return True
    except HttpError as error:
        print(f"Failed to fetch profile: {error}")
        return False


def list_all_messages(service, max_results=None, query=''):
    """
    List all messages in the inbox with pagination support.

    Args:
        service: Gmail API service object
        max_results: Maximum number of messages to retrieve (None for all)
        query: Gmail search query (e.g., 'is:unread', 'from:example@gmail.com')

    Returns:
        list: List of message objects with basic metadata
    """
    messages = []
    page_token = None
    total_fetched = 0

    try:
        print("\nFetching messages from inbox...")

        while True:
            # Request messages with pagination
            results = service.users().messages().list(
                userId='me',
                pageToken=page_token,
                maxResults=500,  # Max per page allowed by API
                q=query
            ).execute()

            # Get messages from current page
            page_messages = results.get('messages', [])

            if not page_messages:
                break

            messages.extend(page_messages)
            total_fetched += len(page_messages)

            print(f"  Fetched {total_fetched} messages...", end='\r')

            # Check if we've reached the max_results limit
            if max_results and total_fetched >= max_results:
                messages = messages[:max_results]
                break

            # Check for next page
            page_token = results.get('nextPageToken')
            if not page_token:
                break

        print(f"\n✓ Total messages fetched: {len(messages)}")
        return messages

    except HttpError as error:
        print(f"\n✗ Error fetching messages: {error}")
        return []


def get_message_details(service, message_id):
    """
    Get full details for a specific message.

    Args:
        service: Gmail API service object
        message_id: The ID of the message to fetch

    Returns:
        dict: Full message object with headers and body
    """
    try:
        message = service.users().messages().get(
            userId='me',
            id=message_id,
            format='full'
        ).execute()
        return message
    except HttpError as error:
        print(f"Error fetching message {message_id}: {error}")
        return None


def display_message_summary(service, messages, limit=10):
    """
    Display a summary of messages with subject and sender.

    Args:
        service: Gmail API service object
        messages: List of message objects (with id and threadId)
        limit: Number of messages to display
    """
    print(f"\n{'='*80}")
    print(f"Displaying first {min(limit, len(messages))} messages:")
    print(f"{'='*80}\n")

    for i, msg in enumerate(messages[:limit]):
        # Fetch full message details
        details = get_message_details(service, msg['id'])

        if not details:
            continue

        # Extract headers
        headers = details.get('payload', {}).get('headers', [])
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        from_addr = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
        date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown')

        # Display summary
        print(f"[{i+1}] {subject[:60]}")
        print(f"    From: {from_addr[:60]}")
        print(f"    Date: {date}")
        print(f"    ID: {msg['id']}")
        print()

    if len(messages) > limit:
        print(f"... and {len(messages) - limit} more messages")
        print()


def extract_email_data(service, messages, max_emails=50):
    """
    Extract relevant data from messages for LLM categorization.

    Args:
        service: Gmail API service object
        messages: List of message objects
        max_emails: Maximum number of emails to process

    Returns:
        list: List of dicts with email data (id, subject, from, snippet)
    """
    email_data = []

    print(f"\nExtracting data from {min(len(messages), max_emails)} emails...")

    for i, msg in enumerate(messages[:max_emails]):
        details = get_message_details(service, msg['id'])

        if not details:
            continue

        headers = details.get('payload', {}).get('headers', [])
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        from_addr = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
        snippet = details.get('snippet', '')

        email_data.append({
            'id': msg['id'],
            'subject': subject,
            'from': from_addr,
            'snippet': snippet
        })

        print(f"  Processing: {i+1}/{min(len(messages), max_emails)}", end='\r')

    print(f"\n✓ Extracted data from {len(email_data)} emails")
    return email_data


def categorize_emails_with_llm(email_data, api_key=None):
    """
    Use Claude API to categorize emails and create labels.

    Args:
        email_data: List of email dicts with id, subject, from, snippet
        api_key: Anthropic API key (or set ANTHROPIC_API_KEY env var)

    Returns:
        dict: Mapping of message_id -> label
    """
    if not api_key:
        api_key = os.environ.get('ANTHROPIC_API_KEY')
        if not api_key:
            raise ValueError(
                "Anthropic API key required. Set ANTHROPIC_API_KEY environment variable "
                "or pass api_key parameter."
            )

    client = Anthropic(api_key=api_key)

    # Prepare email list for Claude
    emails_summary = []
    for email in email_data:
        emails_summary.append({
            'id': email['id'],
            'subject': email['subject'],
            'from': email['from'],
            'preview': email['snippet'][:200]  # Limit snippet length
        })

    prompt = f"""Analyze these {len(emails_summary)} emails and categorize them for a GMAIL CLEANUP operation.

IMPORTANT: Most emails are likely GARBAGE that can be safely deleted. The goal is to identify what can be deleted.

Mark emails as "Garbage" if they are:
- Promotional emails and marketing
- Newsletters and subscriptions
- Social media notifications
- Spam and junk mail
- Shopping promotions and deals
- Automated notifications from services
- Any mass-sent emails

ONLY create specific categories for emails that are important and should be KEPT, such as:
- Personal correspondence from real people
- Important financial documents (bills, statements, receipts for purchases you made)
- Work-related communications
- Legal or government documents
- Critical account notifications (password resets, security alerts)

Emails to categorize:
{json.dumps(emails_summary, indent=2)}

Return a JSON object mapping each email ID to its category label. Format:
{{
  "message_id_1": "Garbage",
  "message_id_2": "Important - Finance",
  "message_id_3": "Garbage",
  ...
}}

Guidelines:
- Be aggressive: when in doubt, mark as "Garbage"
- Most emails should be "Garbage"
- Only create 2-5 non-Garbage categories for truly important emails
- Use "Garbage" for anything promotional, social, or mass-sent
- Keep category names clear and concise

Return ONLY the JSON object, no other text."""

    print("\nSending emails to Claude for categorization...")

    try:
        message = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=4096,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        # Extract JSON from response
        response_text = message.content[0].text

        # Parse JSON response
        categorization = json.loads(response_text)

        print(f"✓ Received categorization for {len(categorization)} emails")

        # Display category distribution
        categories = {}
        for label in categorization.values():
            categories[label] = categories.get(label, 0) + 1

        print("\nCategory distribution:")

        # Show Garbage first and highlighted
        garbage_count = categories.get('Garbage', 0)
        if garbage_count > 0:
            print(f"  🗑️  Garbage: {garbage_count} emails (can be safely deleted)")

        # Show other categories
        for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
            if category != 'Garbage':
                print(f"  ✓  {category}: {count} emails (keep)")

        # Summary
        total = len(categorization)
        if garbage_count > 0:
            percentage = (garbage_count / total) * 100
            print(f"\n  💡 {percentage:.1f}% of emails marked as garbage")

        return categorization

    except Exception as e:
        print(f"✗ Error calling Claude API: {e}")
        raise


def create_gmail_label(service, label_name):
    """
    Create a new label in Gmail if it doesn't exist.

    Args:
        service: Gmail API service object
        label_name: Name of the label to create

    Returns:
        str: Label ID
    """
    try:
        # Check if label already exists
        results = service.users().labels().list(userId='me').execute()
        labels = results.get('labels', [])

        for label in labels:
            if label['name'] == label_name:
                return label['id']

        # Create new label
        label_object = {
            'name': label_name,
            'labelListVisibility': 'labelShow',
            'messageListVisibility': 'show'
        }

        created_label = service.users().labels().create(
            userId='me',
            body=label_object
        ).execute()

        print(f"  Created new label: {label_name}")
        return created_label['id']

    except HttpError as error:
        print(f"Error creating label {label_name}: {error}")
        return None


def apply_labels_to_messages(service, categorization):
    """
    Apply labels to Gmail messages based on categorization.

    Args:
        service: Gmail API service object
        categorization: Dict mapping message_id -> label_name

    Returns:
        int: Number of successfully labeled messages
    """
    print("\nApplying labels to messages...")

    # Create all necessary labels first
    label_cache = {}
    unique_labels = set(categorization.values())

    print(f"\nEnsuring {len(unique_labels)} labels exist...")
    for label_name in unique_labels:
        label_id = create_gmail_label(service, label_name)
        if label_id:
            label_cache[label_name] = label_id

    # Apply labels to messages
    success_count = 0
    total = len(categorization)

    print(f"\nApplying labels to {total} messages...")

    for i, (message_id, label_name) in enumerate(categorization.items()):
        if label_name not in label_cache:
            continue

        try:
            service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'addLabelIds': [label_cache[label_name]]}
            ).execute()

            success_count += 1
            print(f"  Progress: {i+1}/{total} - Applied '{label_name}'", end='\r')

        except HttpError as error:
            print(f"\nError applying label to {message_id}: {error}")

    print(f"\n✓ Successfully labeled {success_count}/{total} messages")
    return success_count


def delete_garbage_emails(service, categorization, auto_delete=False):
    """
    Delete all emails marked as "Garbage".

    Args:
        service: Gmail API service object
        categorization: Dict mapping message_id -> label_name
        auto_delete: If True, delete without confirmation. If False, don't delete.

    Returns:
        int: Number of successfully deleted messages
    """
    # Find all garbage emails
    garbage_ids = [msg_id for msg_id, label in categorization.items() if label == 'Garbage']

    if not garbage_ids:
        print("\nNo garbage emails found.")
        return 0

    print(f"\n⚠️  Found {len(garbage_ids)} emails marked as Garbage")

    # If auto_delete is False, just inform and skip deletion
    if not auto_delete:
        print("  (Use --delete flag to automatically delete garbage emails)")
        print("  Skipping deletion - emails are labeled only.")
        return 0

    # Auto-delete mode: delete without confirmation
    print("  Auto-delete mode: deleting without confirmation...")
    print("  Emails will be moved to Trash (can be recovered within 30 days)")

    # Delete emails
    deleted_count = 0
    total = len(garbage_ids)

    print(f"\nDeleting {total} emails...")

    for i, message_id in enumerate(garbage_ids):
        try:
            service.users().messages().trash(
                userId='me',
                id=message_id
            ).execute()

            deleted_count += 1
            print(f"  Progress: {deleted_count}/{total}", end='\r')

        except HttpError as error:
            print(f"\nError deleting message {message_id}: {error}")

    print(f"\n✓ Successfully deleted {deleted_count}/{total} garbage emails")
    print("  (Emails are in Trash and can be recovered within 30 days)")

    return deleted_count


def main():
    """Main entry point for Gmail cleanup assistant."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description='Gmail Cleanup Assistant - AI-powered email categorization and cleanup',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Label emails only (safe mode, no deletion)
  python main.py

  # Label and automatically delete garbage emails
  python main.py --delete

  # Process 100 emails instead of default 50
  python main.py --max 100

  # Delete garbage from 200 emails
  python main.py --delete --max 200
        """
    )
    parser.add_argument(
        '--delete',
        action='store_true',
        help='Automatically delete emails marked as Garbage (default: only label them)'
    )
    parser.add_argument(
        '--max',
        type=int,
        default=50,
        help='Maximum number of emails to process (default: 50)'
    )

    args = parser.parse_args()

    print("=" * 50)
    print("Gmail Cleanup Assistant with AI Labeling")
    if args.delete:
        print("MODE: Label + Auto-Delete Garbage")
    else:
        print("MODE: Label Only (Safe Mode)")
    print("=" * 50)

    try:
        # Connect to Gmail
        service = get_gmail_service()

        # Test connection
        if not test_connection(service):
            print("\nConnection test failed.")
            return 1

        # List all messages
        print("\n" + "=" * 50)
        print("Listing inbox messages...")
        print("=" * 50)

        # Fetch messages (use args.max)
        messages = list_all_messages(service, max_results=args.max)

        if not messages:
            print("\nNo messages found in inbox.")
            return 0

        # Display summary of first 10 messages
        display_message_summary(service, messages, limit=10)

        print("\n" + "=" * 50)
        print(f"Total messages fetched: {len(messages)}")
        print("=" * 50)

        # Extract email data for LLM
        print("\n" + "=" * 50)
        print("AI-Powered Email Categorization")
        print("=" * 50)

        email_data = extract_email_data(service, messages, max_emails=args.max)

        # Categorize with Claude
        categorization = categorize_emails_with_llm(email_data)

        # Apply labels to Gmail
        print("\n" + "=" * 50)
        print("Applying Labels to Gmail")
        print("=" * 50)

        labeled_count = apply_labels_to_messages(service, categorization)

        # Handle garbage email deletion based on --delete flag
        print("\n" + "=" * 50)
        print("Cleanup Options")
        print("=" * 50)

        garbage_count = sum(1 for label in categorization.values() if label == 'Garbage')

        if garbage_count > 0:
            deleted_count = delete_garbage_emails(service, categorization, auto_delete=args.delete)
        else:
            deleted_count = 0
            print("\nNo garbage emails found - your inbox is clean!")

        print("\n" + "=" * 50)
        print("Summary")
        print("=" * 50)
        print(f"Total emails processed: {len(email_data)}")
        print(f"Successfully labeled: {labeled_count}")
        print(f"Garbage emails deleted: {deleted_count}")
        if deleted_count == 0 and garbage_count > 0 and not args.delete:
            print(f"\n💡 Tip: {garbage_count} garbage emails are labeled but not deleted.")
            print("   Run with --delete flag to automatically remove them.")
        print("\nCheck your Gmail to see the results!")
        print("=" * 50)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
