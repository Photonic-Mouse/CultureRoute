$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $ProjectRoot '.cultureroute.streamlit.pid'

if (-not (Test-Path $PidFile)) {
    Write-Host 'CultureRoute is not running (no PID file found).'
    exit 0
}

$appPid = [int](Get-Content $PidFile -Raw).Trim()
$process = Get-Process -Id $appPid -ErrorAction SilentlyContinue

if (-not $process) {
    Remove-Item -LiteralPath $PidFile -Force
    Write-Host 'CultureRoute was already stopped.'
    exit 0
}

$commandLine = (Get-CimInstance Win32_Process -Filter "ProcessId = $appPid").CommandLine
if ($commandLine -notmatch 'streamlit' -or $commandLine -notmatch 'app\.py') {
    throw "PID $appPid does not appear to be the CultureRoute Streamlit process; refusing to stop it."
}

Stop-Process -Id $appPid -Force
Remove-Item -LiteralPath $PidFile -Force
Write-Host "CultureRoute stopped (PID $appPid)."
