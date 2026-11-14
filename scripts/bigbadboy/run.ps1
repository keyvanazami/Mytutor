# Runs the whole app on the main machine (Windows + WSL): the avatar
# service in WSL and the tutor server here. Started by the "MyTutor"
# scheduled task (scripts/bigbadboy/install-task.ps1), or by hand:
#   powershell -ExecutionPolicy Bypass -File scripts\bigbadboy\run.ps1
# Logs: data\server.log, data\avatar.log. Stop with stop.ps1.
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
New-Item -ItemType Directory -Force data | Out-Null

$avatarCmd = 'cd ~/avatar/service && AVATAR_ENGINE=ditto exec ~/miniconda3/envs/ditto/bin/python -m avatar_service'
$avatar = Start-Process wsl -ArgumentList '-d', 'Ubuntu', '--', 'bash', '-lc', "`"$avatarCmd`"" `
  -RedirectStandardOutput data\avatar.out.log -RedirectStandardError data\avatar.log -PassThru -WindowStyle Hidden
$server = Start-Process .venv\Scripts\python.exe -ArgumentList '-m', 'python_backend' `
  -RedirectStandardOutput data\server.out.log -RedirectStandardError data\server.log -PassThru -WindowStyle Hidden
"$($avatar.Id) $($server.Id)" | Set-Content data\run.pid
# The task lasts as long as the tutor server does.
Wait-Process -Id $server.Id
Stop-Process -Id $avatar.Id -Force -ErrorAction SilentlyContinue
