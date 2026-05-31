"""
Phase 5 — LLM para sugestões do assistente de reunião.
Ollama (local/gratuito): llama3.2:1b | llama3.2:3b | mistral:7b
Groq (API gratuita, rápida): llama-3.1-70b-versatile
Instalar: uv sync --extra phase5
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from loguru import logger
from translator_assistant.config import config


@dataclass
class ConversationTurn:
    speaker: str
    text: str
    language: str = "unknown"


@dataclass
class SuggestionResult:
    question: str
    suggestions: list[str]
    topic: str = ""
    confidence: float = 0.0


class LLMEngine:
    def __init__(self) -> None:
        self._context: list[ConversationTurn] = []
        self._client = None

    def setup(self) -> None:
        # TODO Phase 5:
        # if config.llm.provider == "ollama":
        #     import ollama
        #     self._client = ollama.Client()
        #     self._client.pull(config.llm.model)
        # elif config.llm.provider == "groq":
        #     from groq import Groq
        #     self._client = Groq(api_key=config.llm.groq_api_key)
        raise NotImplementedError("Phase 5 — uv sync --extra phase5")

    def add_turn(self, speaker: str, text: str, language: str = "unknown") -> None:
        self._context.append(ConversationTurn(speaker, text, language))
        if len(self._context) > config.llm.max_context_turns:
            self._context = self._context[-config.llm.max_context_turns:]

    def is_question(self, text: str) -> tuple[bool, float]:
        """Heurística rápida sem LLM — detecta perguntas."""
        t = text.strip()
        if t.endswith("?"):
            return True, 0.95
        starters = [
            "what", "how", "why", "when", "where", "who", "which",
            "could", "would", "can", "will", "should", "is ", "are ", "do ",
            "o que", "como", "por que", "quando", "onde", "quem", "qual",
            "qué", "cómo", "por qué", "cuándo",
        ]
        low = t.lower()
        if any(low.startswith(s) for s in starters):
            return True, 0.75
        return False, 0.1

    def generate_suggestions(self, question: str) -> SuggestionResult:
        # TODO Phase 5: chama LLM com contexto + pergunta
        raise NotImplementedError("Phase 5")

    def _build_prompt(self, question: str) -> str:
        ctx = "\n".join(f"[{t.speaker}]: {t.text}" for t in self._context[-10:])
        return (
            f"You are a real-time meeting assistant. Generate {config.llm.suggestion_count} "
            f"concise response suggestions in {config.llm.response_language}.\n\n"
            f"CONTEXT:\n{ctx}\n\nQUESTION: {question}\n\n"
            f"Respond with exactly {config.llm.suggestion_count} numbered suggestions."
        )
