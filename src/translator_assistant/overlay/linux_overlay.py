"""
LinuxOverlay — overlay para Ubuntu/Linux.
Phase 1: funcional sem invisibilidade. Phase 6: invisibilidade completa.
"""
from __future__ import annotations

import os
from loguru import logger
from PyQt6.QtCore import QTimer

from translator_assistant.overlay.base_overlay import BaseOverlay


def _session_type() -> str:
    s = os.environ.get("XDG_SESSION_TYPE", "").lower()
    if "wayland" in s:
        return "wayland"
    if "x11" in s or os.environ.get("DISPLAY"):
        return "x11"
    return "unknown"


class LinuxOverlay(BaseOverlay):
    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        QTimer.singleShot(0, self._apply_after_show)

    def _apply_after_show(self) -> None:
        ok = self.apply_invisibility()
        session = _session_type()
        if ok:
            self.set_status(True, f"invisível para screen share ✓ [{session}]")
        else:
            self.set_status(False, f"⚠ invisibilidade pendente Phase 6 [{session}]")

    def apply_invisibility(self) -> bool:
        session = _session_type()
        if session == "wayland":
            # TODO Phase 6: zwlr_layer_shell_v1
            logger.warning("Wayland: invisibilidade → Phase 6")
        else:
            # TODO Phase 6: X11 compositor hints
            logger.warning("X11: invisibilidade → Phase 6")
        return False
