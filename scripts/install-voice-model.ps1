$ErrorActionPreference = "Stop"

$modelName = "vosk-model-small-tr-0.3"
$base = Join-Path $env:APPDATA "REX\models"
$target = Join-Path $base $modelName
$zipPath = Join-Path $env:TEMP "$modelName.zip"
$url = "https://alphacephei.com/vosk/models/$modelName.zip"

Write-Host "REX Turkce ses modeli indiriliyor..."
New-Item -ItemType Directory -Force -Path $base | Out-Null

if (Test-Path $target) {
    Write-Host "Ses modeli zaten kurulu: $target"
    exit 0
}

Invoke-WebRequest -Uri $url -OutFile $zipPath
Write-Host "Model arsivi aciliyor..."
Expand-Archive -Path $zipPath -DestinationPath $base -Force
Remove-Item $zipPath -Force

if (!(Test-Path (Join-Path $target "conf\model.conf"))) {
    throw "Ses modeli dogru kurulamadı. Klasoru kontrol et: $target"
}

Write-Host ""
Write-Host "REX Turkce ses modeli hazir!"
Write-Host "Konum: $target"
