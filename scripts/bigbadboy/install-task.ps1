# Registers the "MyTutor" scheduled task that runs run.ps1 as this user
# without anyone being signed in at the screen. It has no trigger: start it
# with  schtasks /run /tn MyTutor  (scripts/bigbadboy.sh start from the Mac).
# Add  -AtStartup  to also start it whenever the machine boots.
param([switch]$AtStartup)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$root\scripts\bigbadboy\run.ps1`"" -WorkingDirectory $root
$principal = New-ScheduledTaskPrincipal -UserId (whoami) -LogonType S4U -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
  -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$params = @{ TaskName = 'MyTutor'; Action = $action; Principal = $principal; Settings = $settings; Force = $true }
if ($AtStartup) { $params.Trigger = New-ScheduledTaskTrigger -AtStartup }
Register-ScheduledTask @params | Out-Null
"task MyTutor registered" + $(if ($AtStartup) { ' (starts at boot)' } else { '' })
