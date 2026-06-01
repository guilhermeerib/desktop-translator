# Translator Assistant — Guia para Claude

## O que é este projeto

Aplicativo de tradução em tempo real com overlay invisível para screen share.
Funciona em Windows (host nativo, não WSL) e Linux/Ubuntu.

**Diferencial principal:** o overlay usa `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)`
no Windows — invisível para Google Meet, Teams, Zoom, OBS (DXGI).
A pessoa remota vê o desktop por trás como se o programa não existisse.

---

## Comandos essenciais

```powershell
uv run translator-assistant          # rodar o app
.\mypip.ps1 <pacote>                 # instalar pacote (wrapper de uv add)
.\mypip.ps1 --phase2                 # instalar deps de uma fase inteira
uv run python -m py_compile src/...  # checar sintaxe de um arquivo
```

### mypip — instalador rápido

`mypip.ps1` é o wrapper local para `uv add`. Aceita pacotes avulsos ou flags de fase:

```powershell
.\mypip.ps1 numpy pillow             # pacotes avulsos
.\mypip.ps1 --phase2                 # audio + STT
.\mypip.ps1 --phase3                 # traducao offline
.\mypip.ps1 --phase4                 # OCR tela
.\mypip.ps1 --phase4-cjk             # OCR kanji/kana/hangul
.\mypip.ps1 --phase5                 # LLM assistente
.\mypip.ps1 --all                    # tudo
```

---

## Arquitetura

```
src/translator_assistant/
├── config.py              # configuração central — altere aqui
├── main.py                # entry point, detecta plataforma
├── overlay/
│   ├── base_overlay.py    # UI base: Qt frameless, sempre no topo
│   ├── windows_overlay.py # WDA_EXCLUDEFROMCAPTURE (invisível)
│   └── linux_overlay.py   # Wayland/X11 (Phase 6)
├── core/
│   ├── audio_capture.py   # WASAPI loopback (Win) / PulseAudio (Linux)
│   ├── stt_engine.py      # faster-whisper local
│   ├── translator.py      # ArgosTranslate offline + deep-translator
│   ├── screen_capture.py  # mss + diff de hash
│   ├── ocr_engine.py      # EasyOCR + PaddleOCR (CJK)
│   ├── llm_engine.py      # Ollama local ou Groq API
│   └── hotkey_manager.py  # hotkeys globais via keyboard lib
└── modes/
    ├── translation_mode.py # pipeline audio+tela → overlay
    └── assistant_mode.py   # detecta perguntas → sugere respostas
```

---

## Fases de desenvolvimento

| Fase | Status | Descrição |
|------|--------|-----------|
| Phase 1 | ✅ Pronto | Overlay invisível, hotkeys globais |
| Phase 2 | 🔄 Em andamento | Captura WASAPI + faster-whisper |
| Phase 3 | ⏳ Pendente | Tradução ArgosTranslate + fallback online |
| Phase 4 | ⏳ Pendente | Captura tela + OCR (EasyOCR + PaddleOCR CJK) |
| Phase 5 | ⏳ Pendente | LLM assistente (Ollama local ou Groq) |
| Phase 6 | ⏳ Pendente | Invisibilidade no Linux (Wayland/X11) |

---

## Dependências por fase

Todas gerenciadas por UV. Os módulos adicionados pelo usuário via `uv add` podem
cair nas `dependencies` principais — revisar e mover para a fase correta se necessário.

| Pacote | Fase | Import | Notas |
|--------|------|--------|-------|
| PyQt6 | 1 | `from PyQt6...` | overlay UI |
| loguru | 1 | `from loguru import logger` | logging |
| keyboard | 1 | `import keyboard` | hotkeys globais |
| numpy | 2 | `import numpy as np` | arrays de áudio |
| sounddevice | 2 | `import sounddevice as sd` | Linux audio |
| pyaudiowpatch | 2 | `import pyaudiowpatch` | Windows WASAPI loopback |
| faster-whisper | 2 | `from faster_whisper import WhisperModel` | STT local |
| argostranslate | 3 | `import argostranslate` | tradução offline |
| deep-translator | 3 | `from deep_translator import GoogleTranslator` | fallback online |
| mss | 4 | `import mss` | screen capture |
| Pillow | 4 | `from PIL import Image` | processamento de imagem |
| easyocr | 4 | `import easyocr` | OCR latim/cirílico/árabe |
| paddleocr | 4-cjk | `from paddleocr import PaddleOCR` | OCR CJK |
| ollama | 5 | `import ollama` | LLM local |
| spacy | 5 | `import spacy` | NLP detecção de pergunta |
| chromadb | 5 | `import chromadb` | RAG vetorial |

---

## Regras de código

- **Imports lazy obrigatórios** para Phase 2+: bibliotecas pesadas (faster_whisper,
  pyaudiowpatch, easyocr, ollama, etc.) devem ser importadas **dentro das funções**
  que as usam — não no topo do arquivo. Isso evita erro de importação se a fase
  não estiver instalada.

- **Thread safety no Qt**: nunca chamar métodos do overlay diretamente de threads
  secundárias. Usar `QObject` com `pyqtSignal` como bridge (ver `_OverlayBridge`
  em `translation_mode.py`).

- **`WS_EX_TRANSPARENT`** no overlay Windows: a janela não recebe foco nem eventos
  de teclado. Hotkeys devem usar a biblioteca `keyboard` (global), não `QShortcut`.

- **Modelo Whisper**: baixado automaticamente na primeira execução em
  `~/.translator-assistant/models/`. Não commitar modelos.

- **Plataforma**: sempre usar `PLATFORM` de `config.py` para branch Windows/Linux.
  Nunca `sys.platform` direto nos módulos.

- **Testar a funcionalidade antes de commitar** (obrigatório): nenhum commit sem
  exercer o que mudou. Rode `uv run pytest` e valide o **comportamento real**, não
  só o import. Escreva o teste junto com a mudança (TDD) e salve-o em `tests/` —
  **não** crie scripts `_scratch_*` temporários. Hardware/rede são simulados
  (Qt offscreen, streams falsos, backends mockados), então tudo roda headless.

---

## Testes

```powershell
uv run pytest                        # roda toda a suíte (tests/)
uv run pytest tests/test_overlay.py  # um arquivo
uv run pytest -k reabre -q           # filtra por nome do teste
```

Precisa das deps de teste + Phase 2/3: `uv sync --extra dev --extra phase2 --extra phase3`.
Os testes não exigem áudio, display nem internet — `tests/conftest.py` força o Qt
em modo `offscreen` e os testes de áudio/tradução usam fakes/mocks.

| Arquivo | Cobre |
|---------|-------|
| `tests/test_config.py` | overrides do `config.local.toml`, `None`→auto |
| `tests/test_translator.py` | skip mesmo idioma, escolha de backend |
| `tests/test_audio_capture.py` | **regressão**: reabre ao trocar saída de áudio |
| `tests/test_overlay.py` | badge de idioma, tradução abaixo, histórico |

---

## Validação estática (sem rodar o app)

```powershell
# Checar sintaxe de todos os arquivos
Get-ChildItem -Recurse -Filter "*.py" src | ForEach-Object {
    uv run python -m py_compile $_.FullName && Write-Host "OK $_"
}

# Verificar imports resolvidos
uv run python -c "import translator_assistant"
```

---

## Atalhos do overlay

| Atalho | Ação |
|--------|------|
| `Ctrl+Shift+T` | mostrar/esconder overlay |
| `Ctrl+Shift+M` | alternar modo tradução ↔ assistente |
| `Ctrl+Shift+Q` | fechar o programa |
| `Ctrl+C` (terminal) | encerrar limpo |

---

## Notas de plataforma

**Windows (principal):**
- Python nativo do Windows (não WSL) — necessário para APIs Win32
- WASAPI loopback via `pyaudiowpatch` — captura qualquer saída de áudio
- Overlay invisível via `WDA_EXCLUDEFROMCAPTURE` — Win10 build 19041+

**Linux/Ubuntu (Phase 6):**
- PipeWire/PulseAudio monitor source para captura de áudio
- Invisibilidade do overlay: Wayland via `zwlr_layer_shell_v1`, X11 via hints
- Testar em Ubuntu real (não WSL) — comportamento do Wayland é diferente
