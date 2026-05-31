"""
Phase 4 — Captura de tela com diff de hash (processa só frames que mudaram).
Instalar: uv sync --extra phase4
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from translator_assistant.config import config


@dataclass
class CaptureRegion:
    x: int; y: int; width: int; height: int


@dataclass
class CaptureResult:
    image: np.ndarray
    region: CaptureRegion
    changed: bool
    change_ratio: float


class ScreenCapture:
    def __init__(self, region: CaptureRegion | None = None) -> None:
        self._region = region
        self._prev_hash: bytes | None = None
        self._sct = None

    def setup(self) -> None:
        # TODO Phase 4:
        # import mss
        # self._sct = mss.mss()
        raise NotImplementedError("Phase 4 — uv sync --extra phase4")

    def capture(self) -> CaptureResult:
        # TODO Phase 4:
        # monitor = self._region_to_monitor()
        # shot = self._sct.grab(monitor)
        # img = np.array(shot)[:, :, :3]  # BGR
        # h = self._phash(img)
        # changed = h != self._prev_hash
        # self._prev_hash = h
        # return CaptureResult(image=img, region=..., changed=changed, change_ratio=...)
        raise NotImplementedError("Phase 4")

    def set_region(self, region: CaptureRegion | None) -> None:
        self._region = region

    @staticmethod
    def _phash(img: np.ndarray) -> bytes:
        from PIL import Image
        small = np.array(Image.fromarray(img).convert("L").resize((8, 8)))
        return (small > small.mean()).tobytes()
