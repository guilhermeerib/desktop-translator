# mypip.ps1 — wrapper para uv add com feedback amigavel
# Uso: .\mypip.ps1 numpy pillow
# Uso: .\mypip.ps1 --phase2   (instala todas as deps do phase2)
# Uso: .\mypip.ps1 --all      (instala tudo)

param(
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Args
)

if ($Args.Count -eq 0) {
    Write-Host "Uso: .\mypip.ps1 <pacote> [pacote2...]" -ForegroundColor Yellow
    Write-Host "     .\mypip.ps1 --phase2    instala phase2 (audio+STT)" -ForegroundColor Yellow
    Write-Host "     .\mypip.ps1 --phase3    instala phase3 (traducao)" -ForegroundColor Yellow
    Write-Host "     .\mypip.ps1 --phase4    instala phase4 (OCR tela)" -ForegroundColor Yellow
    Write-Host "     .\mypip.ps1 --phase4-cjk instala phase4-cjk (kanji)" -ForegroundColor Yellow
    Write-Host "     .\mypip.ps1 --phase5    instala phase5 (LLM)" -ForegroundColor Yellow
    Write-Host "     .\mypip.ps1 --all       instala tudo" -ForegroundColor Yellow
    exit 0
}

$phases = @("--phase2","--phase3","--phase4","--phase4-cjk","--phase5","--all")

if ($Args[0] -in $phases) {
    $extra = $Args[0].TrimStart("-")
    Write-Host "Instalando extra '$extra'..." -ForegroundColor Cyan
    uv sync --extra $extra
} else {
    Write-Host "Instalando: $($Args -join ', ')..." -ForegroundColor Cyan
    uv add @Args
}

if ($LASTEXITCODE -eq 0) {
    Write-Host "OK" -ForegroundColor Green
} else {
    Write-Host "Erro na instalacao" -ForegroundColor Red
}
