import logging
from typing import List, Dict, Optional

import anthropic

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_client: Optional[anthropic.Anthropic] = None

SYSTEM_PROMPT = """You are an expert assistant for a software project.
You have access to the project's codebase, documentation, and database content.
Answer the user's question using only the provided context.
If the context does not contain enough information to answer, say so clearly.
Be concise, accurate, and cite specific sources (file names or table names) where relevant."""


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=get_settings().anthropic_api_key)
    return _client


def build_context(chunks: List[Dict], db_context: str = "") -> str:
    parts = []

    if db_context:
        parts.append(f"=== Database Data ===\n{db_context}")

    if chunks:
        parts.append("=== Project Files & Documents ===")
        for i, chunk in enumerate(chunks, 1):
            source = chunk["metadata"].get("source", "unknown")
            score = chunk.get("relevance_score", "")
            parts.append(f"[{i}] {source} (relevance: {score})\n{chunk['text']}")

    return "\n\n".join(parts) if parts else "No relevant context found."


def generate_response(prompt: str, context: str) -> str:
    s = get_settings()
    message = _get_client().messages.create(
        model=s.claude_model,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {prompt}",
            }
        ],
    )
    return message.content[0].text
