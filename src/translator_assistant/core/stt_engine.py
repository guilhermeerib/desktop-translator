"""
Phase 2 — Speech-to-Text via faster-whisper (local, gratuito).
Modelo baixado automaticamente na primeira execução.
  tiny  ~75MB  ~1s delay  | base ~145MB ~1.5s | small ~460MB ~2.5s
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from loguru import logger

from translator_assistant.config import config


@dataclass
class STTResult:
    text: str
    language: str
    language_prob: float
    duration_s: float
    processing_s: float


class STTEngine:
    def __init__(self) -> None:
        self._model = None

    def load(self) -> None:
        from faster_whisper import WhisperModel

        device = config.stt.device
        if device == "auto":
            try:
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                device = "cpu"

        compute = "float16" if device == "cuda" else config.stt.compute_type

        logger.info(
            f"Carregando Whisper '{config.stt.model_size}' "
            f"[device={device}, compute={compute}]..."
        )
        logger.info("(primeira execução faz download automático do modelo)")

        self._model = WhisperModel(
            config.stt.model_size,
            device=device,
            compute_type=compute,
            download_root=str(config.data_dir / "models"),
        )
        logger.info(f"Whisper '{config.stt.model_size}' pronto")

    def transcribe(self, audio: np.ndarray) -> STTResult:
        if self._model is None:
            raise RuntimeError("STTEngine.load() não foi chamado")

        # Garante float32 normalizado [-1, 1]
        audio = audio.astype(np.float32)
        if audio.max() > 1.0:
            audio = audio / 32768.0

        t0 = time.perf_counter()
        segments, info = self._model.transcribe(
            audio,
            language=config.stt.language or None,  # "" ou None → auto-detecção
            vad_filter=True,
            vad_parameters={
                "min_silence_duration_ms": 500,
                "speech_pad_ms": 200,
            },
            beam_size=5,
            best_of=5,
        )
        # segments é um gerador — consumir aqui dentro do timer
        text = " ".join(s.text for s in segments).strip()
        elapsed = time.perf_counter() - t0

        if text:
            logger.debug(
                f"STT: '{text[:60]}' "
                f"[{info.language} {info.language_probability:.0%}] "
                f"{elapsed:.2f}s"
            )

        return STTResult(
            text=text,
            language=info.language,
            language_prob=info.language_probability,
            duration_s=info.duration,
            processing_s=elapsed,
        )

    @property
    def is_loaded(self) -> bool:
        return self._model is not None
