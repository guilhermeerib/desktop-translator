"""
Configuração central do Translator Assistant.
Todas as fases leem daqui — altere aqui para ajustar comportamento global.
"""
from __future__ import annotations

import platform
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

from loguru import logger

PLATFORM: str = platform.system()  # "Windows" | "Linux" | "Darwin"


@dataclass
class AudioConfig:
    sample_rate: int = 16_000
    channels: int = 1
    chunk_duration_s: float = 3.0
    silence_threshold: float = 0.01
    max_silence_s: float = 1.5


@dataclass
class STTConfig:
    # tiny ~1s | base ~1.5s | small ~2.5s | medium ~5s | large ~10s
    model_size: str = "base"
    device: str = "auto"          # auto | cpu | cuda
    language: str | None = None   # None = auto-detecção
    compute_type: str = "int8"    # int8 (CPU) | float16 (GPU)


@dataclass
class TranslationConfig:
    source_lang: str = "auto"
    target_lang: str = "pt"
    use_offline_first: bool = True
    fallback_online: bool = True


@dataclass
class OCRConfig:
    easyocr_langs: list[str] = field(
        default_factory=lambda: ["en", "pt", "es", "fr", "de", "it", "ru"]
    )
    paddle_langs: list[str] = field(
        default_factory=lambda: ["ch", "japan", "korean"]
    )
    use_paddle_for_cjk: bool = True
    capture_interval_s: float = 1.5
    change_threshold: float = 0.02


@dataclass
class OverlayConfig:
    opacity: float = 0.93
    position: str = "bottom"          # top | bottom
    width: int = 1100
    font_size: int = 13
    hotkey_toggle: str = "ctrl+shift+t"
    hotkey_quit: str = "ctrl+shift+q"
    hotkey_mode: str = "ctrl+shift+m"
    hotkey_edit: str = "ctrl+shift+e"


@dataclass
class LLMConfig:
    provider: str = "ollama"   # ollama | groq
    # llama3.2:1b → CPU fraca | llama3.2:3b → recomendado | mistral:7b → GPU 8GB+
    model: str = "llama3.2:3b"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-70b-versatile"
    max_context_turns: int = 20
    suggestion_count: int = 3
    response_language: str = "pt"


@dataclass
class AppConfig:
    audio: AudioConfig = field(default_factory=AudioConfig)
    stt: STTConfig = field(default_factory=STTConfig)
    translation: TranslationConfig = field(default_factory=TranslationConfig)
    ocr: OCRConfig = field(default_factory=OCRConfig)
    overlay: OverlayConfig = field(default_factory=OverlayConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)

    data_dir: Path = field(
        default_factory=lambda: Path.home() / ".translator-assistant"
    )

    def __post_init__(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "models").mkdir(exist_ok=True)
        (self.data_dir / "history").mkdir(exist_ok=True)
        (self.data_dir / "embeddings").mkdir(exist_ok=True)


# ── Configuração local (não versionada no git) ────────────────────────────
# Um arquivo `config.local.toml` na raiz do projeto sobrescreve os defaults
# acima. É gerado automaticamente na primeira execução e está no .gitignore,
# então cada máquina/usuário ajusta sem alterar código rastreado.

_LOCAL_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config.local.toml"

# seção no TOML -> atributo em AppConfig
_SECTIONS: dict[str, str] = {
    "audio": "audio",
    "stt": "stt",
    "translation": "translation",
    "ocr": "ocr",
    "overlay": "overlay",
    "llm": "llm",
}


def _apply_overrides(cfg: AppConfig, data: dict) -> None:
    for section, attr in _SECTIONS.items():
        table = data.get(section)
        if not isinstance(table, dict):
            continue
        target = getattr(cfg, attr)
        for key, value in table.items():
            if hasattr(target, key):
                setattr(target, key, value)
            else:
                logger.warning(f"config.local.toml: '{section}.{key}' desconhecido — ignorado")
    if "data_dir" in data:
        cfg.data_dir = Path(data["data_dir"])


def _toml_value(v: object) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(_toml_value(x) for x in v) + "]"
    return '"' + str(v).replace('"', '\\"') + '"'


def _generate_local_template(cfg: AppConfig, path: Path) -> None:
    lines = [
        "# Configuração local do Translator Assistant",
        "# Este arquivo NÃO é versionado no git — edite à vontade.",
        "# Sobrescreve os defaults de config.py. Apague o que não quiser mudar.",
        "",
    ]
    for section, attr in _SECTIONS.items():
        target = getattr(cfg, attr)
        lines.append(f"[{section}]")
        for f in fields(target):
            value = getattr(target, f.name)
            if value is None:
                # TOML não tem null — deixa comentado (ausente = automático)
                lines.append(f'# {f.name} = "en"   # ausente = automático (auto-detecção)')
            else:
                lines.append(f"{f.name} = {_toml_value(value)}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def _load_config() -> AppConfig:
    cfg = AppConfig()
    try:
        if _LOCAL_CONFIG_PATH.exists():
            with open(_LOCAL_CONFIG_PATH, "rb") as fh:
                _apply_overrides(cfg, tomllib.load(fh))
            logger.info(f"Config local aplicada: {_LOCAL_CONFIG_PATH.name}")
        else:
            _generate_local_template(cfg, _LOCAL_CONFIG_PATH)
            logger.info(f"Config local gerada: {_LOCAL_CONFIG_PATH} — edite para personalizar")
    except Exception as e:
        logger.warning(f"Falha ao processar config local ({_LOCAL_CONFIG_PATH.name}): {e}")
    return cfg


config = _load_config()
