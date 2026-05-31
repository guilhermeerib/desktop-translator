# setup_windows.ps1
# Como rodar: powershell -ExecutionPolicy Bypass -File setup_windows.ps1

Write-Host ""
Write-Host "=== Translator Assistant - Setup Windows ===" -ForegroundColor Cyan
Write-Host ""

# Verifica UV
$uvExists = Get-Command uv -ErrorAction SilentlyContinue
if (-not $uvExists) {
    Write-Host "UV nao encontrado. Instalando via winget..." -ForegroundColor Yellow
    winget install --id=astral-sh.uv -e
    $machinePath = [System.Environment]::GetEnvironmentVariable("PATH", "Machine")
    $userPath = [System.Environment]::GetEnvironmentVariable("PATH", "User")
    $env:PATH = $machinePath + ";" + $userPath
    $uvExists = Get-Command uv -ErrorAction SilentlyContinue
    if (-not $uvExists) {
        Write-Host "ERRO: UV nao encontrado apos instalacao." -ForegroundColor Red
        Write-Host "Instale manualmente: https://docs.astral.sh/uv/getting-started/installation/" -ForegroundColor Red
        exit 1
    }
}
Write-Host "UV: $(uv --version)" -ForegroundColor Green

# Instala dependencias Phase 1
Write-Host ""
Write-Host "Instalando dependencias (Phase 1 - overlay)..." -ForegroundColor Yellow
uv sync
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERRO no uv sync" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== Setup concluido! ===" -ForegroundColor Green
Write-Host ""
Write-Host "COMANDOS:" -ForegroundColor Cyan
Write-Host "  Rodar:                uv run translator-assistant"
Write-Host "  Instalar audio+STT:   uv sync --extra phase2"
Write-Host "  Instalar traducao:    uv sync --extra phase3"
Write-Host "  Instalar OCR tela:    uv sync --extra phase4"
Write-Host "  Instalar CJK/kanji:   uv sync --extra phase4-cjk"
Write-Host "  Instalar LLM:         uv sync --extra phase5"
Write-Host ""
Write-Host "ATALHOS:" -ForegroundColor Cyan
Write-Host "  Ctrl+Shift+T  - mostrar/esconder overlay"
Write-Host "  Ctrl+Shift+M  - alternar modo traducao / assistente"
Write-Host "  Ctrl+Shift+Q  - fechar"
Write-Host ""
