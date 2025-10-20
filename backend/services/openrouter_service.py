"""OpenRouter service for unified LLM access."""

import os
import logging
from typing import Optional, List, Dict, Any
from openai import OpenAI

logger = logging.getLogger(__name__)


class OpenRouterService:
    """
    Unified service for all LLM calls via OpenRouter.

    Provides access to multiple models through a single API:
    - openai/gpt-oss-120b (default)
    - openai/gpt-5
    - openai/gpt-5-mini
    - google/gemini-2.5-flash
    - z-ai/glm-4.6
    - deepseek/deepseek-chat-v3.1
    """

    # Fixed model list - these are the 6 models we support
    AVAILABLE_MODELS = {
        "openai/gpt-oss-120b": {
            "name": "GPT OSS 120B (Default)",
            "provider": "OpenAI",
            "description": "Large open-source model with strong performance",
        },
        "openai/gpt-5": {
            "name": "GPT-5",
            "provider": "OpenAI",
            "description": "Latest GPT-5 model",
        },
        "openai/gpt-5-mini": {
            "name": "GPT-5 Mini",
            "provider": "OpenAI",
            "description": "Faster, smaller GPT-5 variant",
        },
        "google/gemini-2.5-flash": {
            "name": "Gemini 2.5 Flash",
            "provider": "Google",
            "description": "Google's fast and efficient model",
        },
        "z-ai/glm-4.6": {
            "name": "GLM 4.6",
            "provider": "Z-AI",
            "description": "GLM model version 4.6",
        },
        "deepseek/deepseek-chat-v3.1": {
            "name": "DeepSeek Chat v3.1",
            "provider": "DeepSeek",
            "description": "DeepSeek's conversational model",
        },
    }

    DEFAULT_MODEL = "openai/gpt-oss-120b"

    def __init__(self):
        """Initialize OpenRouter service."""
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not found in environment variables")

        # Initialize OpenAI client with OpenRouter base URL
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key,
        )

        logger.info(f"OpenRouterService initialized with {len(self.AVAILABLE_MODELS)} models")
        logger.info(f"Default model: {self.DEFAULT_MODEL}")

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs,
    ) -> Any:
        """
        Execute chat completion with specified or default model.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model code (e.g., 'openai/gpt-oss-120b'). Uses default if None.
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens in response
            stream: Whether to stream the response
            **kwargs: Additional parameters to pass to the API

        Returns:
            OpenAI ChatCompletion object

        Raises:
            ValueError: If model code is not in available models
        """
        model_code = model or self.DEFAULT_MODEL

        # Validate model
        if model_code not in self.AVAILABLE_MODELS:
            available = ", ".join(self.AVAILABLE_MODELS.keys())
            raise ValueError(
                f"Model '{model_code}' not available. "
                f"Available models: {available}"
            )

        logger.debug(
            f"Chat completion request: model={model_code}, "
            f"messages={len(messages)}, temp={temperature}"
        )

        try:
            response = self.client.chat.completions.create(
                model=model_code,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
                **kwargs,
            )

            logger.debug(f"Chat completion successful with {model_code}")
            return response

        except Exception as e:
            logger.error(f"Error in chat completion with {model_code}: {str(e)}")
            raise

    async def achat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs,
    ) -> Any:
        """
        Async version of chat_completion.

        Note: OpenAI client handles async internally.
        """
        return self.chat_completion(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            **kwargs,
        )

    def get_available_models(self) -> Dict[str, Dict[str, str]]:
        """
        Get dictionary of available models.

        Returns:
            Dict mapping model codes to model info
        """
        return self.AVAILABLE_MODELS.copy()

    def get_default_model(self) -> str:
        """
        Get the default model code.

        Returns:
            str: Default model code
        """
        return self.DEFAULT_MODEL

    def validate_model(self, model_code: str) -> bool:
        """
        Check if a model code is valid.

        Args:
            model_code: Model code to validate

        Returns:
            bool: True if model is available
        """
        return model_code in self.AVAILABLE_MODELS


# Singleton instance
_openrouter_service: Optional[OpenRouterService] = None


def get_openrouter_service() -> OpenRouterService:
    """
    Get singleton OpenRouterService instance.

    Returns:
        OpenRouterService: Singleton service instance
    """
    global _openrouter_service
    if _openrouter_service is None:
        _openrouter_service = OpenRouterService()
    return _openrouter_service
