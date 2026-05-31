"""
Phase 3 — Tradução de texto.
1º ArgosTranslate (offline, local, gratuito)
2º deep-translator (Google, fallback online)
Instalar: uv sync --extra phase3
"""
from __future__ import annotations

from loguru import logger
from translator_assistant.config import config


class Translator:
    def __init__(self) -> None:
        self._argos_loaded = False

    def setup(self, target_lang: str | None = None) -> None:
        # TODO Phase 3:
        # import argostranslate.package, argostranslate.translate
        # argostranslate.package.update_package_index()
        # target = target_lang or config.translation.target_lang
        # available = argostranslate.package.get_available_packages()
        # pkg = next((p for p in available if p.from_code == "en" and p.to_code == target), None)
        # if pkg: argostranslate.package.install_from_path(pkg.download())
        # self._argos_loaded = True
        raise NotImplementedError("Phase 3 — uv sync --extra phase3")

    def translate(self, text: str, source: str = "auto", target: str | None = None) -> str:
        if not text.strip():
            return text
        _target = target or config.translation.target_lang

        if config.translation.use_offline_first and self._argos_loaded:
            try:
                return self._argos(text, source, _target)
            except Exception as e:
                logger.warning(f"ArgosTranslate falhou: {e}")

        if config.translation.fallback_online:
            return self._online(text, source, _target)
        return text

    def _argos(self, text: str, source: str, target: str) -> str:
        # import argostranslate.translate
        # return argostranslate.translate.translate(text, source, target)
        raise NotImplementedError("Phase 3")

    def _online(self, text: str, source: str, target: str) -> str:
        # from deep_translator import GoogleTranslator
        # return GoogleTranslator(source=source, target=target).translate(text)
        raise NotImplementedError("Phase 3")
