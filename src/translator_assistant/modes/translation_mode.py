"""
Phase 2 — Pipeline de áudio em tempo real.
AudioCapture → STTEngine → (Translator Phase 3) → overlay
Thread-safe: usa QObject signal para atualizar o overlay da thread de áudio.
"""
from __future__ import annotations

import threading

import numpy as np
from loguru import logger
from PyQt6.QtCore import QObject, pyqtSignal

from translator_assistant.config import config
from translator_assistant.core.audio_capture import get_audio_capture, AudioCapture
from translator_assistant.core.stt_engine import STTEngine
from translator_assistant.overlay.base_overlay import BaseOverlay


class _OverlayBridge(QObject):
    """
    Ponte thread-safe entre worker threads e o overlay (Qt main thread).
    Sinais são sempre despachados na main thread via Qt event loop.
    """
    audio_signal = pyqtSignal(str, str)   # translated, original
    status_signal = pyqtSignal(bool, str) # ok, message

    def __init__(self, overlay: BaseOverlay) -> None:
        super().__init__()
        self.audio_signal.connect(overlay.update_audio)
        self.status_signal.connect(overlay.set_status)


class TranslationMode:
    """
    Orquestra os pipelines de áudio e tela.
    Phase 2: áudio funcional. Tela: Phase 4.
    """

    def __init__(self, overlay: BaseOverlay) -> None:
        self._overlay = overlay
        self._bridge = _OverlayBridge(overlay)
        self._running = False

        self._audio: AudioCapture | None = None
        self._stt: STTEngine | None = None

        # Phase 3 — preenchido quando translator estiver pronto
        self._translator = None

    # ── Controle ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._setup_and_run, daemon=True).start()

    def stop(self) -> None:
        self._running = False
        if self._audio:
            self._audio.stop()

    # ── Setup (roda em thread separada para não bloquear a UI) ───────────────

    def _setup_and_run(self) -> None:
        try:
            self._bridge.status_signal.emit(False, "carregando Whisper...")

            self._stt = STTEngine()
            self._stt.load()

            # Phase 3: descomente quando translator estiver implementado
            # from translator_assistant.core.translator import Translator
            # self._translator = Translator()
            # self._translator.setup()

            self._audio = get_audio_capture()
            self._audio.start(self._on_audio_chunk)

            self._bridge.status_signal.emit(True, "escutando — invisível para screen share ✓")
            logger.info("Pipeline de áudio ativo")

        except Exception as e:
            logger.exception(f"Erro ao iniciar pipeline de áudio: {e}")
            self._bridge.status_signal.emit(False, f"erro: {e}")

    # ── Callback de áudio (chamado em thread interna do AudioCapture) ─────────

    def _on_audio_chunk(self, audio: np.ndarray, sample_rate: int) -> None:
        if not self._running or self._stt is None:
            return

        try:
            result = self._stt.transcribe(audio)

            if not result.text.strip():
                return  # silêncio ou sem fala detectada

            # Phase 3: tradução real
            if self._translator is not None:
                translated = self._translator.translate(
                    result.text, source=result.language
                )
            else:
                # Sem tradução ainda — exibe original em ambos os campos
                translated = result.text

            # Atualiza overlay na main thread via sinal Qt
            self._bridge.audio_signal.emit(translated, result.text)

        except Exception as e:
            logger.error(f"Erro no pipeline de áudio: {e}")
