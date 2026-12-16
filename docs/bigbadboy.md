# The main machine (bigbadboy)

The app's home is bigbadboy, a Windows PC with an RTX 4090. The Mac is for
development. On bigbadboy:

| What | Where |
| --- | --- |
| Tutor server (this repo's code) | `C:\Users\o\mytutor`, Windows Python venv in `.venv`, HTTPS on port 8888 |
| Keys and settings | `C:\Users\o\mytutor\.env` (not in git) |
| Learners, reports, saved animations | `data\`, `progress-reports\` there. This is the real copy now |
| HTTPS certificate | `certs\` there, signed by a private CA made for it (`certs\mytutor-ca.pem`) |
| Avatar service + Ditto | in WSL Ubuntu, `~/avatar` (see `avatar_service/README.md`) |
| Logs | `data\server.log`, `data\avatar.log` |

Open it at **https://192.168.50.113:8888** (or `https://bigbadboy:8888`).

## Everyday commands (from the Mac)

```bash
scripts/deploy-bigbadboy.sh      # copy this checkout's code there (never .env, certs, data or faces)
scripts/bigbadboy.sh restart     # restart the tutor server and the avatar service
scripts/bigbadboy.sh status      # is it up
scripts/bigbadboy.sh logs        # last lines of the server log (logs avatar for the other)
```

`deploy-bigbadboy.sh` copies the working tree as it is, committed or not,
so what runs there is whatever was last deployed. Python packages: if
`python_backend/requirements.txt` changed, run on bigbadboy
`.venv\Scripts\python -m pip install -r python_backend\requirements.txt`.

## How it stays running

A scheduled task named `MyTutor` runs `scripts\bigbadboy\run.ps1` as user
`o`, with nobody signed in at the screen. It has no trigger, so after a
reboot it must be started (`scripts/bigbadboy.sh start`). To start it at
every boot, run once on bigbadboy:

```
powershell -ExecutionPolicy Bypass -File C:\Users\o\mytutor\scripts\bigbadboy\install-task.ps1 -AtStartup
```

## Restarting on bigbadboy itself

Double-click `C:\Users\o\mytutor\restart.cmd` (it asks for admin rights).
It runs `scripts\bigbadboy\restart.ps1`, which stops whatever holds port
8888 and the avatar service, starts the `MyTutor` task again, and waits
until both answer. Admin matters: a server started over SSH from the Mac
runs elevated, and a normal shell gets "Access denied" when it tries to
stop it.

## iPad, once

The iPad must trust the certificate before the mic and camera work:

1. AirDrop `certs/bigbadboy-ca.pem` (on the Mac, not in git) to the iPad.
2. Settings > General > VPN & Device Management: install the profile.
3. Settings > General > About > Certificate Trust Settings: turn on full
   trust for "MyTutor local CA (bigbadboy)".

The certificate names `bigbadboy`, `bigbadboy.local` and 192.168.50.113. If
the router gives bigbadboy another address, use the name, or make a new
certificate.

## Animations

Manim is installed in the venv there (`pip install manim`) with LaTeX, so
the tutor can draw new animations with typeset math (the Mac has no LaTeX
and draws text only). LaTeX is MiKTeX, installed for all users with winget
(`winget install MiKTeX.MiKTeX --scope machine`), plus the packages Manim's
template uses (standalone, preview, amsmath, amsfonts, babel-english,
cm-super and a few more, added with `miktex --admin packages install`).
MiKTeX only runs with the real Windows user folders, which is why
`animations.py` passes those folder variables to the render on Windows. The library
videos (`animation_library\videos`, git-ignored) and the saved generated
ones (`data\animations`) were copied from the Mac. Videos rendered on the
Mac later have to be copied again:

```bash
scp -r animation_library/videos o@bigbadboy:C:/Users/o/mytutor/animation_library/
```
