from typing import Protocol


class AIProvider(Protocol):
    """Define the contract for AI providers."""

    async def generate(
        self,
        system_prompt: str,
        user_query: str,
    ) -> str: ...
