# hafiza kurulumu (Windows). Kullanım:
#   irm https://raw.githubusercontent.com/thehypr43/claude-hafiza/main/install.ps1 | iex
# Üç komutu ~/.claude/skills altına indirir. Tekrar çalıştırmak günceller.
# Hiçbir projeye dokunmaz; hafıza bir klasörde ancak orada /hafiza yazınca açılır.

$ErrorActionPreference = 'Stop'
$base = 'https://raw.githubusercontent.com/thehypr43/claude-hafiza/main'
$files = @(
    'skills/hafiza/SKILL.md',
    'skills/hafiza/scripts/hafiza.py',
    'skills/hafiza-kontrol/SKILL.md',
    'skills/hafiza-kapat/SKILL.md'
)

$python = Get-Command python -ErrorAction SilentlyContinue
if ($python) { & $python.Source --version *> $null }
if (-not $python -or $LASTEXITCODE -ne 0) {
    Write-Host 'Python bulunamadı. Önce https://www.python.org/downloads/ adresinden kur (kurulumda "Add python.exe to PATH" işaretli olsun), sonra bu komutu tekrar çalıştır.' -ForegroundColor Red
    return
}

$root = Join-Path $HOME '.claude'
foreach ($file in $files) {
    $dest = Join-Path $root $file
    New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
    Invoke-WebRequest -Uri "$base/$file" -OutFile $dest -UseBasicParsing
}

Write-Host 'hafiza kuruldu.' -ForegroundColor Green
Write-Host 'Kullanmak için: Claude Code''da proje klasöründe bir oturum aç ve /hafiza yaz.'
Write-Host 'Açık oturumlar komutu görmüyorsa yeni oturum aç.'
