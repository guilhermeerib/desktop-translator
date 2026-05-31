"""
Phase 4 — OCR multilingue com detecção automática de script.
EasyOCR → latim, cirílico, árabe, etc.
PaddleOCR → CJK: chinês (簡/繁), japonês (漢字・かな・カナ), coreano (한글)
Instalar: uv sync --extra phase4 (+ phase4-cjk para CJK)
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
import numpy as np

from translator_assistant.config import config


@dataclass
class OCRResult:
    text: str
    blocks: list[dict]            # [{text, confidence, bbox}]
    detected_scripts: list[str]   # ["latin", "cjk", ...]
    engine_used: str              # "easyocr" | "paddleocr" | "both"


def detect_script(text: str) -> list[str]:
    scripts: set[str] = set()
    for ch in text:
        name = unicodedata.name(ch, "")
        if any(k in name for k in ("CJK", "HIRAGANA", "KATAKANA", "HANGUL")):
            scripts.add("cjk")
        elif "LATIN" in name:
            scripts.add("latin")
        elif "CYRILLIC" in name:
            scripts.add("cyrillic")
        elif "ARABIC" in name:
            scripts.add("arabic")
    return list(scripts) or ["latin"]


class OCREngine:
    def __init__(self) -> None:
        self._easy = None
        self._paddle = None

    def setup(self) -> None:
        # TODO Phase 4:
        # import easyocr
        # self._easy = easyocr.Reader(
        #     config.ocr.easyocr_langs,
        #     model_storage_directory=str(config.data_dir / "models" / "easyocr"),
        # )
        # if config.ocr.use_paddle_for_cjk:
        #     from paddleocr import PaddleOCR
        #     self._paddle = {lang: PaddleOCR(use_angle_cls=True, lang=lang)
        #                     for lang in config.ocr.paddle_langs}
        raise NotImplementedError("Phase 4 — uv sync --extra phase4")

    def extract(self, image: np.ndarray) -> OCRResult:
        # TODO Phase 4: roda EasyOCR, detecta CJK, roda PaddleOCR se necessário, merge
        raise NotImplementedError("Phase 4")
