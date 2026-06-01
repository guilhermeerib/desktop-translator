"""
Phase 3 — Tradução de texto.
1º ArgosTranslate (offline, local, gratuito) — se instalado
2º deep-translator (Google, fallback online)
Instalar offline: uv sync --extra phase3
"""
from __future__ import annotations

from loguru import logger

from translator_assistant.config import config


class Translator:
    def __init__(self) -> None:
        self._argos_loaded = False
        self._online_ok = False

    def setup(self, target_lang: str | None = None) -> None:
        """Detecta os backends disponíveis. Não levanta erro se faltar algum —
        cai no que estiver presente (online por padrão)."""
        # Backend online (deep-translator) — leve, sem download de modelo.
        try:
            import deep_translator  # noqa: F401
            self._online_ok = True
            logger.info("Tradução online (deep-translator/Google) disponível")
        except ImportError:
            logger.warning("deep-translator não instalado — tradução online indisponível")

        # Backend offline (ArgosTranslate) — opcional.
        if config.translation.use_offline_first:
            try:
                import argostranslate.package
                import argostranslate.translate  # noqa: F401

                target = target_lang or config.translation.target_lang
                argostranslate.package.update_package_index()
                available = argostranslate.package.get_available_packages()
                for pkg in available:
                    if pkg.to_code == target:
                        try:
                            argostranslate.package.install_from_path(pkg.download())
                        except Exception as e:
                            logger.debug(f"Argos: {pkg.from_code}->{pkg.to_code} não instalado: {e}")
                self._argos_loaded = True
                logger.info("Tradução offline (ArgosTranslate) disponível")
            except ImportError:
                logger.info("argostranslate não instalado — usando apenas tradução online")
            except Exception as e:
                logger.warning(f"Falha ao preparar ArgosTranslate: {e}")

    def translate(self, text: str, source: str = "auto", target: str | None = None) -> str:
        text = text.strip()
        if not text:
            return text
        _target = target or config.translation.target_lang

        # Mesmo idioma — não traduz.
        if source != "auto" and source == _target:
            return text

        if config.translation.use_offline_first and self._argos_loaded:
            try:
                return self._argos(text, source, _target)
            except Exception as e:
                logger.warning(f"ArgosTranslate falhou: {e}")

        if config.translation.fallback_online and self._online_ok:
            try:
                return self._online(text, source, _target)
            except Exception as e:
                logger.warning(f"Tradução online falhou: {e}")

        return text  # sem backend — devolve original

    def _argos(self, text: str, source: str, target: str) -> str:
        import argostranslate.translate
        src = source if source and source != "auto" else "en"
        return argostranslate.translate.translate(text, src, target)

    def _online(self, text: str, source: str, target: str) -> str:
        from deep_translator import GoogleTranslator
        return GoogleTranslator(source=source or "auto", target=target).translate(text)
