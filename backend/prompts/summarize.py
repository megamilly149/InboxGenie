from llama_index.core.llms import ChatMessage

def build_summarize_messages(text: str) -> list[ChatMessage]:
    """Build messages for simple text summarization."""
    system = (
        "You summarize email and document content efficiently. "
        "Output a concise summary with key points, decisions, and action items. "
        "Avoid filler and redundancy."
    )
    return [
        ChatMessage(role="system", content=system),
        ChatMessage(role="user", content=f"Summarize the following text:\n\n{text.strip()}")
    ]
