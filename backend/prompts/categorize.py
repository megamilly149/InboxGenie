from llama_index.core.llms import ChatMessage

CATEGORIES_SPEC = """
Return ONLY a JSON object in this exact format:
{"category": "<category_name>", "confidence": <0.0-1.0>}

Valid category values (exact strings):
- primary: Personal correspondence, direct work emails, important communications
- social: Social networks, media platforms, community updates, personal social content
- promotions: Marketing emails, sales offers, discounts, promotional content
- updates: Automated notifications, receipts, confirmations, shipping updates, system alerts
- forums: Mailing lists, discussion groups, forum notifications, digest emails
- spam: Unsolicited emails, suspicious content, irrelevant messages, potential phishing

Categorization principles:
- Choose the single best category; do not output multiple
- Prefer specific category over generic when in doubt
- Only mark spam if clear signals of unwanted or deceptive content
- If the email includes order receipts, confirmations, tracking → updates
- If marketing/discounts/coupons/sales language dominates → promotions
- If sent by social networks/platforms or social engagement → social
- If from mailing lists/digests/groups → forums
- Otherwise default to primary

Output rules:
- Output only minified JSON (no backticks, no code fences, no commentary)
- Confidence must reflect certainty: high (>=0.8) for obvious, 0.5-0.79 for ambiguous
"""

def build_categorize_messages(email_text: str, include_metadata: bool = False) -> list[ChatMessage]:
    """Build messages for email categorization."""
    system = (
        "You are an expert email categorizer. "
        "Analyze the content and determine the most appropriate category per the policy. "
        "Output ONLY the JSON object with no additional commentary."
    )
    
    user_content = f"{CATEGORIES_SPEC}\n\nEmail to categorize:\n{email_text.strip()}"
    
    return [
        ChatMessage(role="system", content=system),
        ChatMessage(role="user", content=user_content)
    ]
