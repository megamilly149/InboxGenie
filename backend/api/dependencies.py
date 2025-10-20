from functools import lru_cache
from core.config import Settings
from services.ai_service import AIService
from services.eval_service import CategorizationEvalService, get_eval_service

@lru_cache()
def get_settings() -> Settings:
    """Get application settings (cached)."""
    return Settings()

@lru_cache()
def get_ai_service() -> AIService:
    """Get AI service instance (cached)."""
    # AIService now uses OpenRouter directly
    return AIService()


def get_categorization_eval_service() -> CategorizationEvalService:
    """Get evaluation service singleton."""

    return get_eval_service()
