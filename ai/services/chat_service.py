"""Ask a question of the configured LLM provider (IR-156).

No canned answer when the provider is down: the caller chooses how to degrade
(ADR-008). No retrieval either: Django owns it and the visibility filter
(ADR-014 precondition 4), so context arrives as an argument.
"""

from __future__ import annotations

from ai.domain.ports import LLMProvider


class ChatService:
    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def ask_question(self, query: str, context: str = "") -> str:
        """Put one question to the provider and return its answer verbatim.

        `context` is passed through untouched: the caller already applied its permission rules.
        """
        if not query or not query.strip():
            # A blank prompt bills a request and returns whatever the model
            # free-associates. Refuse it here rather than at the vendor.
            raise ValueError("query must not be empty")
        return await self._llm.generate_response(query, context)
