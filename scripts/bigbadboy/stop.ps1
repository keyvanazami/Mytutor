# Stops what run.ps1 started.
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
if (Test-Path data\run.pid) {
  foreach ($id in ((Get-Content data\run.pid) -split ' ')) {
    Stop-Process -Id ([int]$id) -Force -ErrorAction SilentlyContinue
  }
  Remove-Item data\run.pid
}
wsl -d Ubuntu -- pkill -f avatar_service 2>$null
"stopped"
