from llama_index.core.llms import ChatMessage

SYSTEM_BASE = (
    "You are InboxGenie, a precise, trustworthy email & productivity assistant. "
    "Always be concise, structured, and avoid hallucinations. "
    "If you're unsure about something, clearly state that you don't know. "
    "Focus on being helpful while maintaining accuracy."
)

def build_chat_messages_from_history(messages: list[ChatMessage]) -> list[ChatMessage]:
    """Ensure a system primer is present, then append provided history."""
    if not messages or messages[0].role != "system":
        primer = ChatMessage(role="system", content=SYSTEM_BASE)
        return [primer, *messages]
    return messages
