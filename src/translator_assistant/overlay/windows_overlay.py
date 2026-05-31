"""
WindowsOverlay — overlay invisível para Windows 10 build 2004+ e Windows 11.

SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE) exclui a janela de qualquer
API de captura (Windows Graphics Capture, DXGI). A pessoa remota vê o desktop
por trás do overlay pixel-perfect, como se o programa não existisse.

Compatível com: Google Meet, Microsoft Teams, Zoom, OBS (DXGI),
  Slack Huddle, Discord Go Live, Windows Snipping Tool, Xbox Game Bar.
Não funciona em: OBS modo BitBlt (legado), RDP.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
from loguru import logger
from PyQt6.QtCore import QTimer

from translator_assistant.overlay.base_overlay import BaseOverlay

# Windows API constants
WDA_EXCLUDEFROMCAPTURE = 0x00000011  # Windows 10 build 2004+
GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020   # cliques passam para a janela abaixo
WS_EX_LAYERED    = 0x00080000    # habilita transparência
WS_EX_NOACTIVATE = 0x08000000   # não rouba foco

_user32 = ctypes.windll.user32
_SetAffinity = _user32.SetWindowDisplayAffinity
_SetAffinity.argtypes = [ctypes.wintypes.HWND, ctypes.wintypes.DWORD]
_SetAffinity.restype  = ctypes.wintypes.BOOL

_GetLong = _user32.GetWindowLongW
_GetLong.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
_GetLong.restype  = ctypes.c_long

_SetLong = _user32.SetWindowLongW
_SetLong.argtypes = [ctypes.wintypes.HWND, ctypes.c_int, ctypes.c_long]
_SetLong.restype  = ctypes.c_long


class WindowsOverlay(BaseOverlay):
    """
    Overlay Phase 1 — totalmente funcional.
    Phases 2-5 conectadas via update_audio(), update_screen(), update_suggestion().
    """

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        # QTimer 0ms: executa após o event loop criar o HWND nativo
        QTimer.singleShot(0, self._apply_after_show)

    def _apply_after_show(self) -> None:
        ok = self.apply_invisibility()
        if ok:
            self.set_status(True, "invisível para screen share ✓")
            logger.info("✅ WDA_EXCLUDEFROMCAPTURE aplicado")
        else:
            self.set_status(False, "⚠ invisibilidade indisponível — verifique Windows 10 build 2004+")
            logger.warning("⚠️  SetWindowDisplayAffinity falhou")
            self._log_windows_version()

    def apply_invisibility(self) -> bool:
        hwnd = int(self.winId())

        # 1. Excluir de todas as APIs de captura de tela
        if not _SetAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE):
            logger.error(f"SetWindowDisplayAffinity falhou. Código: {ctypes.get_last_error()}")
            return False

        # 2. Click-through + sem roubo de foco
        style = _GetLong(hwnd, GWL_EXSTYLE)
        _SetLong(hwnd, GWL_EXSTYLE, style | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_NOACTIVATE)

        logger.debug(f"HWND {hwnd:#010x} | ExStyle {style:#010x} → {style | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_NOACTIVATE:#010x}")
        return True

    def _on_edit_mode_changed(self, enabled: bool) -> None:
        hwnd = int(self.winId())
        style = _GetLong(hwnd, GWL_EXSTYLE)
        if enabled:
            # remove click-through para receber eventos de mouse
            _SetLong(hwnd, GWL_EXSTYLE, style & ~WS_EX_TRANSPARENT)
        else:
            _SetLong(hwnd, GWL_EXSTYLE, style | WS_EX_TRANSPARENT)

    @staticmethod
    def _log_windows_version() -> None:
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
            build = winreg.QueryValueEx(key, "CurrentBuildNumber")[0]
            ver   = winreg.QueryValueEx(key, "DisplayVersion")[0]
            logger.warning(f"Windows build {build} ({ver}) — requerido: build 19041+")
        except Exception:
            pass
