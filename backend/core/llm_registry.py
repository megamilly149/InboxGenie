from typing import TypedDict, Optional

class ProviderModelConfig(TypedDict):
    model: str
    supports_stream: bool

LLM_REGISTRY: dict[str, dict[str, ProviderModelConfig]] = {
    "cerebras": {
        "gpt_oss_120b": {"model": "gpt-oss-120b", "supports_stream": True},
        # Add more Cerebras models here as needed
    },
    "groq": {
        "gpt_oss_120b": {"model": "openai/gpt-oss-120b", "supports_stream": True},
        # Add more Groq models here as needed
    }
}

def resolve_model(provider: str, model_key: str) -> str:
    """Resolve provider and model key to actual model name."""
    if provider not in LLM_REGISTRY:
        raise ValueError(f"Unknown provider: {provider}")
    if model_key not in LLM_REGISTRY[provider]:
        raise ValueError(f"Unknown model key '{model_key}' for provider '{provider}'")
    return LLM_REGISTRY[provider][model_key]["model"]

def get_available_providers() -> list[str]:
    """Get list of available providers."""
    return list(LLM_REGISTRY.keys())

def get_available_models(provider: str) -> list[str]:
    """Get list of available model keys for a provider."""
    return list(LLM_REGISTRY.get(provider, {}).keys())
