# Translator Assistant

Tradução em tempo real de áudio e tela com overlay **invisível para screen share** — a pessoa remota não vê nada, só você.

> Funciona em Windows (principal) e Linux/Ubuntu.

---

## O diferencial

A maioria dos apps de tradução aparece na tela compartilhada. Este não.

No Windows, o overlay usa a API oficial `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)` — qualquer ferramenta de captura (Google Meet, Teams, Zoom, OBS) recebe a tela sem o overlay. Você vê as traduções e sugestões normalmente; quem está do outro lado vê seu desktop como se o programa não existisse.

```
Você vê:              |  Pessoa remota vê:
──────────────────────|──────────────────────
[seu desktop]         |  [seu desktop]
┌─────────────────┐   |
│ 🎤 Hello, can   │   |   (nada aqui)
│    you explain? │   |
│ 💡 Claro, nossa │   |
│    abordagem... │   |
└─────────────────┘   |
```

---

## Funcionalidades

**Modo Tradução** — traduz em tempo real o que você ouve e o que está na tela:
- Captura de áudio do sistema (WASAPI loopback — funciona com stereo, fone, HDMI, Bluetooth)
- Speech-to-Text local via [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (sem enviar dados para a nuvem)
- Tradução offline com ArgosTranslate + fallback online
- OCR de tela para textos em qualquer idioma, incluindo chinês, japonês e coreano (kanji, kana, hangul)

**Modo Assistente de Reunião** — ajuda em tempo real durante calls:
- Identifica o tema da conversa pelo transcript
- Detecta quando uma pergunta é feita
- Sugere respostas contextuais geradas por LLM local (Ollama) ou Groq API (gratuito)
- Tudo visível só para você, invisível para os outros

---

## Requisitos

- Windows 10 build 19041+ ou Ubuntu 22.04+ (invisibilidade no Linux em breve)
- Python 3.11+
- [UV](https://docs.astral.sh/uv/) para gerenciar dependências

> **Não use WSL** — o overlay e a captura de áudio precisam do Windows nativo.

---

## Instalação

```powershell
# 1. Clone o projeto
git clone https://github.com/seu-usuario/translator-assistant
cd translator-assistant

# 2. Setup (instala UV se necessário e configura o ambiente)
powershell -ExecutionPolicy Bypass -File setup_windows.ps1

# 3. Rodar
uv run translator-assistant
```

Na primeira execução o modelo Whisper (`base`, ~145MB) é baixado automaticamente para `~/.translator-assistant/models/`.

---

## Instalação por fases

Instale só o que precisar, quando precisar:

```powershell
.\mypip.ps1 --phase2      # áudio + Speech-to-Text (faster-whisper)
.\mypip.ps1 --phase3      # tradução offline (ArgosTranslate)
.\mypip.ps1 --phase4      # OCR de tela (EasyOCR)
.\mypip.ps1 --phase4-cjk  # OCR para chinês, japonês, coreano
.\mypip.ps1 --phase5      # assistente com LLM (Ollama)
.\mypip.ps1 --all         # tudo de uma vez
```

---

## Atalhos

| Atalho | Ação |
|--------|------|
| `Ctrl+Shift+T` | mostrar / esconder overlay |
| `Ctrl+Shift+M` | alternar modo tradução ↔ assistente |
| `Ctrl+Shift+Q` | fechar o programa |
| `Ctrl+C` no terminal | encerrar limpo |

Os atalhos são **globais** — funcionam mesmo sem o overlay em foco.

---

## Stack técnica

| Componente | Tecnologia | Custo |
|---|---|---|
| Overlay invisível | PyQt6 + `WDA_EXCLUDEFROMCAPTURE` | gratuito |
| Captura de áudio | pyaudiowpatch (WASAPI loopback) | gratuito |
| Speech-to-Text | faster-whisper (local) | gratuito |
| Tradução | ArgosTranslate (offline) + deep-translator | gratuito |
| OCR | EasyOCR + PaddleOCR (CJK) | gratuito |
| LLM assistente | Ollama local ou Groq API free tier | gratuito |

Tudo roda localmente. Nenhum dado de áudio ou texto é enviado para servidores externos (exceto se configurar Groq para o assistente).

---

## Estrutura do projeto

```
translator-assistant/
├── src/translator_assistant/
│   ├── config.py               # configuração central
│   ├── main.py                 # entry point
│   ├── overlay/
│   │   ├── base_overlay.py     # UI base (PyQt6 frameless)
│   │   ├── windows_overlay.py  # invisibilidade Windows
│   │   └── linux_overlay.py    # invisibilidade Linux (Phase 6)
│   ├── core/
│   │   ├── audio_capture.py    # WASAPI loopback / PulseAudio
│   │   ├── stt_engine.py       # faster-whisper
│   │   ├── translator.py       # ArgosTranslate + fallback
│   │   ├── screen_capture.py   # mss + diff de hash
│   │   ├── ocr_engine.py       # EasyOCR + PaddleOCR
│   │   ├── llm_engine.py       # Ollama / Groq
│   │   └── hotkey_manager.py   # hotkeys globais
│   └── modes/
│       ├── translation_mode.py # pipeline tradução
│       └── assistant_mode.py   # pipeline assistente
├── pyproject.toml
├── mypip.ps1                   # helper para instalar pacotes
├── setup_windows.ps1           # setup inicial
├── CLAUDE.md                   # instruções para o Claude AI
└── README.md
```

---

## Status das fases

| Fase | Status | Descrição |
|------|--------|-----------|
| Phase 1 | ✅ Completo | Overlay invisível + hotkeys globais |
| Phase 2 | 🔄 Em andamento | Captura WASAPI + faster-whisper |
| Phase 3 | ⏳ Pendente | Tradução ArgosTranslate + fallback online |
| Phase 4 | ⏳ Pendente | Captura de tela + OCR multilingue |
| Phase 5 | ⏳ Pendente | LLM assistente (Ollama / Groq) |
| Phase 6 | ⏳ Pendente | Invisibilidade no Linux (Wayland/X11) |

---

## Configuração

Na primeira execução é gerado um `config.local.toml` na raiz do projeto. Edite
**esse arquivo** — ele **não é versionado no git**, então cada máquina/usuário
ajusta sem mexer em código rastreado. Ele sobrescreve os defaults de
`src/translator_assistant/config.py`; apague as linhas que não quiser mudar.

```toml
[stt]
model_size = "base"      # tiny | base | small | medium | large (velocidade × precisão)
# language = "en"        # ausente = auto-detecção

[translation]
target_lang = "pt"       # pt (Brasil) | en | es | fr | de | ja | zh | ko ...
use_offline_first = true # tenta ArgosTranslate antes do online
fallback_online = true   # usa Google (deep-translator) se o offline falhar

[overlay]
width = 1100
opacity = 0.93

[llm]
provider = "ollama"      # ollama (local) | groq (API gratuita)
model = "llama3.2:3b"    # llama3.2:1b | llama3.2:3b | mistral:7b
```

> Os defaults ficam em `config.py`. Para mudar o padrão de **todos** os clones,
> edite lá; para ajustes só seus, use o `config.local.toml`.

---

## Licença

MIT
