$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $ProjectRoot '.cultureroute.streamlit.pid'
$LogFile = Join-Path $ProjectRoot 'streamlit.log'
$ErrorLogFile = Join-Path $ProjectRoot 'streamlit.error.log'

Set-Location $ProjectRoot

if (Test-Path $PidFile) {
    $existingPid = [int](Get-Content $PidFile -Raw).Trim()
    $existingProcess = Get-Process -Id $existingPid -ErrorAction SilentlyContinue
    if ($existingProcess) {
        Write-Host "CultureRoute is already running (PID $existingPid)."
        exit 0
    }
    Remove-Item -LiteralPath $PidFile -Force
}

$python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $python) {
    $python = (Get-Command py -ErrorAction SilentlyContinue).Source
}
if (-not $python) {
    throw 'Python was not found on PATH.'
}

$arguments = if ((Split-Path -Leaf $python) -eq 'py.exe') {
    @('-3.11', '-m', 'streamlit', 'run', 'app.py', '--server.address', 'localhost', '--server.port', '8502')
} else {
    @('-m', 'streamlit', 'run', 'app.py', '--server.address', 'localhost', '--server.port', '8502')
}

$process = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $ProjectRoot -RedirectStandardOutput $LogFile -RedirectStandardError $ErrorLogFile -PassThru -WindowStyle Hidden
$process.Id | Set-Content -LiteralPath $PidFile

Write-Host "CultureRoute started at http://localhost:8502 (PID $($process.Id))."
Write-Host "Logs: $LogFile"
