param()

$projectRoot = [System.IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot '..')
)
$serverRoot = Join-Path $projectRoot 'server'
$clientRoot = Join-Path $projectRoot 'client'
$serverPython = Join-Path $serverRoot '.venv\Scripts\python.exe'
$envFile = Join-Path $serverRoot '.env'
$logDirectory = Join-Path $projectRoot 'tmp'

if (-not (Test-Path -LiteralPath $serverPython)) {
    throw 'Missing server/.venv. Install the backend dependencies first.'
}

if (-not (Test-Path -LiteralPath $envFile)) {
    throw 'Missing server/.env. Configure DASHSCOPE_API_KEY first.'
}

$nodeVersion = (& node --version).TrimStart('v')
$nodeMajor = [int]($nodeVersion.Split('.')[0])
if ($nodeMajor -lt 20) {
    throw "Node.js 20 or newer is required. Current version: $nodeVersion. Run: nvm use 22.14.0"
}

New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null

$serverProcess = Start-Process `
    -FilePath $serverPython `
    -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8765' `
    -WorkingDirectory $serverRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $logDirectory 'server.stdout.log') `
    -RedirectStandardError (Join-Path $logDirectory 'server.stderr.log') `
    -PassThru

try {
    $serverReady = $false
    for ($attempt = 0; $attempt -lt 30; $attempt += 1) {
        Start-Sleep -Milliseconds 250
        try {
            $health = Invoke-RestMethod `
                -Uri 'http://127.0.0.1:8765/health' `
                -TimeoutSec 1
            if ($health.status -eq 'ok') {
                $serverReady = $true
                break
            }
        }
        catch {
            # The server can take a moment to import its dependencies.
        }
    }

    if (-not $serverReady) {
        throw 'The speech server failed to start. See tmp/server.stderr.log.'
    }

    Push-Location $clientRoot
    try {
        npm run preview
    }
    finally {
        Pop-Location
    }
}
finally {
    if (-not $serverProcess.HasExited) {
        Stop-Process -Id $serverProcess.Id -Force
    }
}
