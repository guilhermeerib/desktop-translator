"""Testes da configuração central e do mecanismo de config local (TOML)."""
import tomllib

from translator_assistant.config import (
    AppConfig,
    _apply_overrides,
    _generate_local_template,
    _toml_value,
)


def test_toml_value_serializa_tipos():
    assert _toml_value(True) == "true"
    assert _toml_value(False) == "false"
    assert _toml_value(3) == "3"
    assert _toml_value(1.5) == "1.5"
    assert _toml_value("pt") == '"pt"'
    assert _toml_value(["a", "b"]) == '["a", "b"]'


def test_apply_overrides_altera_campos():
    cfg = AppConfig()
    _apply_overrides(cfg, {"translation": {"target_lang": "en"}, "overlay": {"width": 999}})
    assert cfg.translation.target_lang == "en"
    assert cfg.overlay.width == 999


def test_apply_overrides_ignora_chave_desconhecida():
    cfg = AppConfig()
    _apply_overrides(cfg, {"translation": {"naoexiste": 1}})
    assert not hasattr(cfg.translation, "naoexiste")


def test_template_local_roundtrip_trata_none(tmp_path):
    """O default stt.language é None — não pode virar a string "None" no TOML;
    ao recarregar deve continuar None (auto-detecção do Whisper)."""
    cfg = AppConfig()
    path = tmp_path / "config.local.toml"
    _generate_local_template(cfg, path)

    data = tomllib.loads(path.read_text(encoding="utf-8"))
    assert "language" not in data.get("stt", {})  # None fica comentado, não emitido

    cfg2 = AppConfig()
    _apply_overrides(cfg2, data)
    assert cfg2.stt.language is None
    assert cfg2.translation.target_lang == cfg.translation.target_lang
