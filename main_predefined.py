#!/usr/bin/env python3
"""
Gmail Cleanup Assistant - VERSION WITH PREDEFINED LABELS
This version uses a fixed set of labels instead of letting Claude create them dynamically.
"""

# Copy all imports and functions from main.py, but modify the prompt

# PREDEFINED LABEL SET
PREDEFINED_LABELS = [
    "Garbage",
    "Keep - Personal",
    "Keep - Work",
    "Keep - Finance",
    "Keep - Important"
]

# Modified prompt for categorize_emails_with_llm:
PROMPT_WITH_PREDEFINED_LABELS = """Analyze these emails and categorize them for a GMAIL CLEANUP operation.

IMPORTANT: Most emails are likely GARBAGE that can be safely deleted.

You MUST use ONLY these predefined labels:
- "Garbage" - Promotional emails, newsletters, social media, spam, shopping, automated notifications
- "Keep - Personal" - Personal correspondence from real people
- "Keep - Work" - Work-related communications and professional emails
- "Keep - Finance" - Bills, bank statements, receipts, financial documents
- "Keep - Important" - Legal documents, government mail, critical notifications

Emails to categorize:
{emails_json}

Return a JSON object mapping each email ID to ONE of the predefined labels above. Format:
{{
  "message_id_1": "Garbage",
  "message_id_2": "Keep - Finance",
  "message_id_3": "Garbage",
  ...
}}

Guidelines:
- Use ONLY the 5 labels listed above
- Be aggressive: when in doubt, mark as "Garbage"
- Most emails should be "Garbage"
- Do not create any new label names

Return ONLY the JSON object, no other text."""

print("""
This is an ALTERNATIVE version of main.py that uses PREDEFINED LABELS.

Predefined labels:
""")

for label in PREDEFINED_LABELS:
    print(f"  • {label}")

print("""
To use this approach:
1. Copy the PREDEFINED_LABELS list to main.py
2. Update the prompt in categorize_emails_with_llm() function
3. Replace lines 278-316 with the prompt above

This ensures consistent, predictable labels instead of dynamic ones.
""")
