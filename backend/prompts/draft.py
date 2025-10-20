from llama_index.core.llms import ChatMessage

def build_draft_messages(
    prompt: str,
    tone: str = "professional",
    include_signature: bool = True
) -> list[ChatMessage]:
    """Build messages for email drafting (prompt + tone)."""
    signature = "\n\nBest regards,\n[Your name]" if include_signature else ""
    system = (
        "You draft high-quality, professional emails. "
        f"Tone: {tone}. "
        "Structure: clear subject line if needed, appropriate greeting, organized body, and professional closing. "
        "Avoid over-formality unless requested. Do not invent facts."
    )
    user_content = f"Draft an email for: {prompt.strip()}" + signature
    return [
        ChatMessage(role="system", content=system),
        ChatMessage(role="user", content=user_content)
    ]
