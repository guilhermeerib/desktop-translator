"""
Hotkeys globais — funcionam independente de qual janela está em foco.
Usa a biblioteca `keyboard` que hookeia no nível do sistema (Windows/Linux).
Necessário porque o overlay tem WS_EX_TRANSPARENT e não recebe foco.
"""
from __future__ import annotations

from loguru import logger
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from translator_assistant.config import config


class HotkeyManager(QObject):
    """
    Registra hotkeys globais e despacha ações para a main thread via sinais Qt.
    Os callbacks do `keyboard` rodam em thread separada — sinais garantem
    que as operações no overlay ocorram na main thread.
    """

    _toggle_sig = pyqtSignal()
    _mode_sig = pyqtSignal()
    _quit_sig = pyqtSignal()

    def __init__(self, overlay) -> None:
        super().__init__()
        self._overlay = overlay
        self._toggle_sig.connect(overlay._toggle_visibility)
        self._mode_sig.connect(overlay._toggle_mode)
        self._quit_sig.connect(self._do_quit)

    def start(self) -> None:
        try:
            import keyboard

            keyboard.add_hotkey(config.overlay.hotkey_quit,   self._quit_sig.emit,   suppress=False)
            keyboard.add_hotkey(config.overlay.hotkey_toggle, self._toggle_sig.emit, suppress=False)
            keyboard.add_hotkey(config.overlay.hotkey_mode,   self._mode_sig.emit,   suppress=False)

            logger.info(
                f"Hotkeys globais registradas: "
                f"{config.overlay.hotkey_toggle} toggle | "
                f"{config.overlay.hotkey_mode} modo | "
                f"{config.overlay.hotkey_quit} fechar"
            )
        except Exception as e:
            logger.warning(f"Hotkeys globais não disponíveis: {e}")

    def stop(self) -> None:
        try:
            import keyboard
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass

    def _do_quit(self) -> None:
        logger.info("Encerrando via hotkey...")
        self.stop()
        QApplication.quit()
