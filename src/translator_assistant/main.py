"""Entry point do Translator Assistant."""
from __future__ import annotations

import signal
import sys
from loguru import logger
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from translator_assistant.config import config, PLATFORM

logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    level="DEBUG",
)
logger.add(
    config.data_dir / "app.log",
    rotation="5 MB",
    retention="7 days",
    level="INFO",
)


def _get_overlay_class():
    if PLATFORM == "Windows":
        from translator_assistant.overlay.windows_overlay import WindowsOverlay
        return WindowsOverlay
    elif PLATFORM == "Linux":
        from translator_assistant.overlay.linux_overlay import LinuxOverlay
        return LinuxOverlay
    else:
        logger.error(f"Plataforma não suportada: {PLATFORM}")
        sys.exit(1)


def main() -> None:
    logger.info(f"Iniciando Translator Assistant v0.1.0 [{PLATFORM}]")
    logger.info(f"Dados em: {config.data_dir}")

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # ── Overlay ──────────────────────────────────────────────────────────────
    overlay = _get_overlay_class()()
    overlay.show()

    # ── Hotkeys globais ───────────────────────────────────────────────────────
    from translator_assistant.core.hotkey_manager import HotkeyManager
    hotkeys = HotkeyManager(overlay)
    hotkeys.start()

    # ── Ctrl+C no terminal encerra o programa limpo ───────────────────────────
    def _sigint_handler(*_):
        logger.info("Ctrl+C detectado — encerrando...")
        hotkeys.stop()
        app.quit()

    signal.signal(signal.SIGINT, _sigint_handler)

    # Timer periódico permite que o Python processe sinais (SIGINT) mesmo
    # com o event loop do Qt rodando — sem isso Ctrl+C no terminal não funciona
    sigint_timer = QTimer()
    sigint_timer.setInterval(200)
    sigint_timer.timeout.connect(lambda: None)
    sigint_timer.start()

    # ── Pipeline de áudio (inicia após overlay estar pronto) ──────────────────
    from translator_assistant.modes.translation_mode import TranslationMode
    mode = TranslationMode(overlay)
    QTimer.singleShot(500, mode.start)

    logger.info("Pressione Ctrl+C no terminal ou Ctrl+Shift+Q para fechar")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
