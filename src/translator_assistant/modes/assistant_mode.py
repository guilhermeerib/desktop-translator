"""
Phase 5 — Modo Assistente de Reunião.
Escuta → transcript → detecta pergunta → gera sugestões → overlay (invisível).
"""
from __future__ import annotations

import threading
import time
from loguru import logger

from translator_assistant.config import config
from translator_assistant.core.llm_engine import LLMEngine
from translator_assistant.overlay.base_overlay import BaseOverlay


class AssistantMode:
    SUGGESTION_TTL_S = 30

    def __init__(self, overlay: BaseOverlay) -> None:
        self._overlay = overlay
        self._llm = LLMEngine()
        self._last_suggestion_t = 0.0

    def setup(self) -> None:
        # TODO Phase 5: self._llm.setup()
        logger.info("AssistantMode: implementar Phase 5")

    def process_transcript(self, text: str, language: str, speaker: str = "participant") -> None:
        if not text.strip():
            return
        self._llm.add_turn(speaker, text, language)

        is_q, conf = self._llm.is_question(text)
        if not is_q or conf < 0.6:
            if time.time() - self._last_suggestion_t > self.SUGGESTION_TTL_S:
                self._overlay.clear_suggestion()
            return

        logger.info(f"Pergunta detectada ({conf:.0%}): {text[:60]}...")
        threading.Thread(target=self._generate, args=(text,), daemon=True).start()

    def _generate(self, question: str) -> None:
        try:
            result = self._llm.generate_suggestions(question)
            self._overlay.update_suggestion(result.question, result.suggestions)
            self._last_suggestion_t = time.time()
        except NotImplementedError:
            logger.info("AssistantMode: LLM pendente (Phase 5)")
        except Exception as e:
            logger.error(f"Erro ao gerar sugestões: {e}")
