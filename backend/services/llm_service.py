from typing import Sequence
import logging
from llama_index.llms.cerebras import Cerebras
from llama_index.llms.groq import Groq
from llama_index.core.llms import ChatMessage
from core.config import Settings

logger = logging.getLogger(__name__)

class LLMService:
    """Manages LLM providers with automatic fallback."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self._init_primary_llm()
        self._init_fallback_llm()
    
    def _init_primary_llm(self):
        """Initialize primary LLM (Cerebras)."""
        try:
            self.primary = Cerebras(
                model=self.settings.primary_model_name(),
                api_key=self.settings.cerebras_api_key,
            )
            logger.info("Initialized Cerebras with model: %s", self.settings.primary_model_name())
        except Exception as e:
            logger.error("Failed to initialize Cerebras: %s", e)
            raise
    
    def _init_fallback_llm(self):
        """Initialize fallback LLM (Groq) if configured."""
        self.fallback = None
        if not self.settings.has_fallback():
            logger.info("No fallback LLM configured")
            return
        
        try:
            fallback_model = self.settings.fallback_model_name()
            self.fallback = Groq(
                model=fallback_model,
                api_key=self.settings.groq_api_key
            )
            logger.info("Initialized Groq fallback with model: %s", fallback_model)
        except Exception as e:
            logger.warning("Could not initialize Groq fallback: %s", e)
    
    async def generate(self, messages: Sequence[ChatMessage]) -> str:
        """Generate response with automatic fallback."""
        # Try primary LLM
        try:
            logger.debug("Attempting primary LLM (%s)", self.settings.default_provider)
            resp = await self.primary.achat(list(messages))
            return resp.message.content
        except Exception as e:
            logger.warning("Primary LLM failed: %s", e)
            
            # Try fallback if available
            if self.fallback:
                try:
                    logger.info("Attempting fallback LLM (Groq)")
                    resp = await self.fallback.achat(list(messages))
                    return resp.message.content
                except Exception as fb_e:
                    logger.error("Fallback LLM also failed: %s", fb_e)
            
            # Re-raise original error if no fallback or fallback failed
            raise e
    
    def get_provider_status(self) -> dict:
        """Get status of available providers."""
        return {
            "primary": {
                "provider": self.settings.default_provider,
                "model": self.settings.primary_model_name(),
                "available": self.primary is not None
            },
            "fallback": {
                "provider": self.settings.fallback_provider,
                "model": self.settings.fallback_model_name(),
                "available": self.fallback is not None
            }
        }
