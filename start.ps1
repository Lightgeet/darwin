# Windows PowerShell 5.1 or PowerShell 7. Keep the server in this terminal.
param(
    [ValidateRange(1, 65535)]
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    $checkVersion = 'import sys; sys.exit(sys.version_info[:2] != (3, 14))'
    if (-not (Test-Path -LiteralPath $python)) {
        $defaultMatches = $false
        if (Get-Command python.exe -ErrorAction SilentlyContinue) {
            & python.exe -c $checkVersion
            $defaultMatches = $LASTEXITCODE -eq 0
        }
        if ($defaultMatches) {
            & python.exe -m venv .venv
        } elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
            & py.exe -3.14 -m venv .venv
        } else {
            throw 'Install Python 3.14 and try again.'
        }
        if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.14 and try again.' }
    }
    & $python -c $checkVersion
    if ($LASTEXITCODE -ne 0) {
        throw 'The existing .venv uses a different Python version. Use the manual setup in docs/api.md with a separate Python 3.14 environment.'
    }

    # Skip dependency downloads on later launches unless a lock file changes.
    $pipStamp = '.venv\darwin-requirements.txt'
    if (!(Test-Path $pipStamp) -or (Get-Content $pipStamp -Raw) -cne (Get-Content 'requirements.txt' -Raw)) {
        & $python -m pip install --disable-pip-version-check -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
        Copy-Item -LiteralPath 'requirements.txt' -Destination $pipStamp
    }

    $npmStamp = 'web\node_modules\darwin-lock.json'
    if (!(Test-Path $npmStamp) -or (Get-Content $npmStamp -Raw) -cne (Get-Content 'web\package-lock.json' -Raw)) {
        & npm.cmd --prefix web ci --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw 'Web dependency installation failed. Check Node.js and npm.' }
        Copy-Item -LiteralPath 'web\package-lock.json' -Destination $npmStamp
    }

    & npm.cmd --prefix web run build
    if ($LASTEXITCODE -ne 0) { throw 'Dashboard build failed.' }

    Write-Host "Open http://127.0.0.1:$Port after startup. Press Ctrl+C to stop."
    & $python -m uvicorn api.main:app --host 127.0.0.1 --port $Port
    if ($LASTEXITCODE -ne 0) { throw 'Server stopped unexpectedly. To change ports, run .\start.ps1 -Port 8001.' }
} finally {
    Pop-Location
}
