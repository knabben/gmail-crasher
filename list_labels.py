#!/usr/bin/env python3
"""
List all labels in Gmail account
"""

from main import get_gmail_service

def list_all_labels():
    """List all labels in the Gmail account."""
    service = get_gmail_service()

    results = service.users().labels().list(userId='me').execute()
    labels = results.get('labels', [])

    if not labels:
        print('No labels found.')
        return

    print("\n" + "=" * 80)
    print("Gmail Labels")
    print("=" * 80 + "\n")

    # Separate system labels from user labels
    system_labels = []
    user_labels = []

    for label in labels:
        if label['type'] == 'system':
            system_labels.append(label)
        else:
            user_labels.append(label)

    # Display system labels
    print("SYSTEM LABELS (built-in, cannot be deleted):")
    print("-" * 80)
    for label in sorted(system_labels, key=lambda x: x['name']):
        print(f"  • {label['name']} (ID: {label['id']})")

    # Display user labels
    print("\nUSER LABELS (custom, can be deleted):")
    print("-" * 80)
    if user_labels:
        for label in sorted(user_labels, key=lambda x: x['name']):
            print(f"  • {label['name']} (ID: {label['id']})")
    else:
        print("  (No custom labels yet)")

    print("\n" + "=" * 80)
    print(f"Total: {len(system_labels)} system labels, {len(user_labels)} user labels")
    print("=" * 80)

if __name__ == "__main__":
    list_all_labels()
