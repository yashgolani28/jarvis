$ErrorActionPreference = 'Stop'
$Agent = Join-Path $PSScriptRoot '..\services\agent'
Push-Location $Agent
try {
    if (-not (Test-Path '.venv\Scripts\python.exe')) {
        py -3.11 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 virtual environment creation failed.' }
    }
    $Python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
    & $Python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }
    & $Python -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw 'Playwright installation failed.' }
    if (-not (Test-Path '.env')) {
        $Token = & $Python -c "import secrets; print(secrets.token_urlsafe(32))"
        if ($LASTEXITCODE -ne 0) { throw 'Token generation failed.' }
        @(
            "JARVIS_ACCESS_TOKEN=$Token"
            "LOCAL_LLM_URL=http://localhost:11434"
            "MODEL_NAME=qwen2.5:3b"
            "APPROVED_FOLDERS="
            "APPROVED_APPS="
        ) | Set-Content -Encoding ascii '.env'
        Write-Host 'Created a local .env file. Read its token locally when connecting; never publish it.'
    } else {
        Write-Host 'Preserved existing .env. Ensure JARVIS_ACCESS_TOKEN is configured.'
    }
    Write-Host 'Backend setup finished. From services/agent, run .venv\Scripts\python.exe main.py after starting Ollama.'
} finally {
    Pop-Location
}
