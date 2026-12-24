from typing import Generator
from ai.infrastructure.settings import settings
from ai.domain.ports import LLMProvider, EmbeddingProvider
from ai.infrastructure.openai_adapter import OpenAILLMProvider, OpenAIEmbeddingProvider

# Singleton instances so we don't recreate clients on every request
_llm_provider = None
_embedding_provider = None

def get_llm_provider() -> LLMProvider:
    global _llm_provider
    if _llm_provider is None:
        if settings.LLM_PROVIDER == "openai":
            _llm_provider = OpenAILLMProvider()
        else:
            # Raise, never fall back to a mock: a typo must not become wrong output.
            raise ValueError(f"Unknown LLM_PROVIDER: {settings.LLM_PROVIDER!r}")
    return _llm_provider

def get_embedding_provider() -> EmbeddingProvider:
    """Construct the one embedding adapter directly.

    No provider setting: it could disagree with Django's ``EmbeddingSpace`` about
    what produced a vector (ADR-015).
    """
    global _embedding_provider
    if _embedding_provider is None:
        _embedding_provider = OpenAIEmbeddingProvider()
    return _embedding_provider
