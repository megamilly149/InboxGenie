import json
import logging
from typing import Tuple, Sequence, Optional
from llama_index.core.llms import ChatMessage
from services.openrouter_service import get_openrouter_service
from api.models import EmailCategory
from prompts.summarize import build_summarize_messages
from prompts.categorize import build_categorize_messages
from prompts.draft import build_draft_messages

logger = logging.getLogger(__name__)


class AIService:
    """High-level AI operations using OpenRouter."""

    def __init__(self, model: Optional[str] = None):
        """
        Initialize AI service.

        Args:
            model: Optional model code to use (defaults to gpt-oss-120b)
        """
        self.openrouter = get_openrouter_service()
        self.default_model = model or self.openrouter.DEFAULT_MODEL

    def _convert_messages(self, messages: Sequence[ChatMessage]) -> list[dict]:
        """Convert LlamaIndex ChatMessage objects to OpenAI format."""
        return [{"role": msg.role, "content": msg.content} for msg in messages]

    async def chat(
        self, messages: Sequence[ChatMessage], model: Optional[str] = None
    ) -> str:
        """
        Handle general chat requests with message history.

        Args:
            messages: List of ChatMessage objects
            model: Optional model code to use

        Returns:
            str: Generated response
        """
        openai_messages = self._convert_messages(messages)
        response = self.openrouter.chat_completion(
            messages=openai_messages, model=model or self.default_model
        )
        return response.choices[0].message.content

    async def summarize(self, text: str, model: Optional[str] = None) -> str:
        """
        Summarize text content.

        Args:
            text: Text to summarize
            model: Optional model code to use

        Returns:
            str: Summary
        """
        messages = build_summarize_messages(text)
        openai_messages = self._convert_messages(messages)
        response = self.openrouter.chat_completion(
            messages=openai_messages, model=model or self.default_model
        )
        return response.choices[0].message.content

    async def categorize(
        self, text: str, model: Optional[str] = None
    ) -> Tuple[EmailCategory, float]:
        """
        Categorize email content.

        Args:
            text: Email text to categorize
            model: Optional model code to use

        Returns:
            Tuple of (EmailCategory, confidence score)
        """
        messages = build_categorize_messages(text)
        openai_messages = self._convert_messages(messages)
        response = self.openrouter.chat_completion(
            messages=openai_messages,
            model=model or self.default_model,
            temperature=0.3,  # Lower temperature for categorization
        )
        raw_response = response.choices[0].message.content

        try:
            # Parse JSON response
            data = json.loads(raw_response.strip())
            category = EmailCategory(data["category"])
            confidence = float(data.get("confidence", 0.7))
            confidence = max(0.0, min(confidence, 1.0))  # Clamp to [0, 1]

            logger.info(f"Categorized as {category.value} with confidence {confidence}")
            return category, confidence

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning(
                f"Failed to parse categorization response: {e}. Raw: {raw_response}"
            )
            # Fallback parsing
            return self._fallback_categorize(raw_response)
    
    def _fallback_categorize(self, response: str) -> Tuple[EmailCategory, float]:
        """Fallback categorization when JSON parsing fails."""
        response_lower = response.lower()
        
        # Check for category keywords in response
        for category in EmailCategory:
            if category.value in response_lower:
                logger.info(f"Fallback categorization: {category.value}")
                return category, 0.5
        
        # Default to primary if no match
        logger.warning("No category match in fallback, defaulting to primary")
        return EmailCategory.primary, 0.4
    
    async def draft_email(
        self, prompt: str, tone: str = "professional", model: Optional[str] = None
    ) -> str:
        """
        Draft an email based on prompt and tone.

        Args:
            prompt: Email draft instructions
            tone: Desired tone (professional, casual, formal, etc.)
            model: Optional model code to use

        Returns:
            str: Drafted email
        """
        messages = build_draft_messages(prompt=prompt, tone=tone)
        openai_messages = self._convert_messages(messages)
        response = self.openrouter.chat_completion(
            messages=openai_messages, model=model or self.default_model
        )
        return response.choices[0].message.content

    def get_service_status(self) -> dict:
        """Get status of AI service and available models."""
        return {
            "ai_service": "active",
            "provider": "OpenRouter",
            "default_model": self.default_model,
            "available_models": list(self.openrouter.get_available_models().keys()),
        }
