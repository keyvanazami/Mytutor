# Restarts the app on bigbadboy: stops the tutor server (whatever holds
# port 8888, even one started elevated over SSH) and the avatar service,
# then starts the MyTutor scheduled task again and waits until it answers.
# Needs an admin shell; restart.cmd in the repo root opens one for you.
#   powershell -ExecutionPolicy Bypass -File scripts\bigbadboy\restart.ps1
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$port = 8888

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
  [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { Write-Warning 'Not elevated: a server started over SSH may refuse to stop. Use restart.cmd.' }

"Stopping..."
& "$PSScriptRoot\stop.ps1" | Out-Null
schtasks /end /tn MyTutor 2>$null | Out-Null

# Anything still holding the port (an older server run.pid doesn't know about).
$deadline = (Get-Date).AddSeconds(15)
do {
  $pids = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique)
  foreach ($id in $pids) {
    "  stopping process $id on port $port"
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
    if (Get-Process -Id $id -ErrorAction SilentlyContinue) { taskkill /PID $id /T /F | Out-Null }
  }
  if ($pids.Count -eq 0) { break }
  Start-Sleep -Milliseconds 500
} while ((Get-Date) -lt $deadline)
if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
  Write-Error "Port $port is still in use; could not stop the old server. Try again from an admin shell, or reboot."
  exit 1
}
wsl -d Ubuntu -- pkill -f avatar_service 2>$null

"Starting..."
schtasks /run /tn MyTutor | Out-Null
$deadline = (Get-Date).AddSeconds(90)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 2
  try {
    $r = & curl.exe -sk --max-time 3 "https://127.0.0.1:$port/healthz"
    if ($r -match '"ok":\s*true') { "Tutor server is up: https://192.168.50.113:$port"; break }
  } catch {}
}
if ((Get-Date) -ge $deadline) { Write-Error 'Tutor server did not come up in 90 s. See data\server.log.'; exit 1 }

# The avatar service can take a little longer to load its model.
$deadline = (Get-Date).AddSeconds(60)
while ((Get-Date) -lt $deadline) {
  $code = wsl -d Ubuntu -- curl -s -o /dev/null -w '%{http_code}' --max-time 3 http://127.0.0.1:8890/
  if ($code -and $code -ne '000') { 'Avatar service is up.'; exit 0 }
  Start-Sleep -Seconds 2
}
Write-Warning 'Avatar service did not answer in 60 s. See data\avatar.log.'
