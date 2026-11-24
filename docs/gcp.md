# MyTutor on Google Cloud (trusted testers)

A second copy of the tutor for a few families Keyvan invites. bigbadboy
stays the main home ([bigbadboy.md](bigbadboy.md)). Plan and reasons:
https://claude.ai/artifact/JA6kLPDV5SDvZb9uR3P68N

| What | Where |
| --- | --- |
| Tutor server | Cloud Run service `mytutor`, region us-west1, project `mytutor-testers` (or `GCP_PROJECT`) |
| Sign-in | Identity-Aware Proxy (Google accounts), plus the family list below |
| Family list | `gs://<project>-data/families.json` (local copy `deploy/gcp/families.json`, git-ignored) |
| Each family's learners, reports, captures, feedback, minutes used | `gs://<project>-data/families/<id>/` |
| Library index + videos, saved animations | `gs://<project>-data/library/`, `gs://<project>-data/animations/` |
| Gemini key | Secret Manager `gemini-api-key`, a key made in this project only |
| Spend | Budget alert (emails), and the app's daily minutes per family |

Everything is done from the Mac with `scripts/deploy-gcp.sh`.

## What is different from home

- **Sign-in.** IAP lets only invited Google accounts reach the page. The
  server reads `X-Goog-Authenticated-User-Email` (`FAMILY_HEADER`) and
  serves only addresses in `families.json` (`FAMILIES_FILE`). A missing or
  broken file locks everyone out rather than letting everyone in.
- **One folder per family** (`python_backend/families.py`). Learners, parent
  reports and PIN, Debug captures and feedback live under
  `FAMILIES_DIR/<id>/`. Two parents' addresses in one family share it.
- **Time limits.** `DAILY_SESSION_MINUTES` per family per day (60 unless
  `families.json` says `daily_minutes`), counted in Pacific time
  (`USAGE_TIMEZONE`). `SESSION_MAX_MINUTES=55`, because Cloud Run cuts a
  socket at 60 minutes: two minutes before the end the tutor is asked to
  wrap up, then the board says "Time for a break! Tap Start to keep
  going." `MAX_LIVE_SESSIONS=4` sessions at once.
- **Animations** come from the library and the saved clips only. The image
  has no Manim or LaTeX, so nothing new is drawn and the critic is off.
- **No photo avatar.** `AVATAR_URL` is unset; the drawn characters work.
- The `/ws` socket must come from the app's own page (Origin check).

All of these settings are unset at home, so bigbadboy and the Mac behave
as before. `python -m python_backend.settings` lists them.

## First time

1. Install the Google Cloud CLI on the Mac (`brew install --cask
   google-cloud-sdk`) and sign in: `gcloud auth login`.
2. Find the billing account: `gcloud billing accounts list`.
3. Run setup (pick another project id if `mytutor-testers` is taken; ids
   are global):

   ```bash
   BILLING_ACCOUNT=XXXXXX-XXXXXX-XXXXXX BUDGET_USD=50 scripts/deploy-gcp.sh setup
   ```

   It creates the project, links billing, turns on the APIs, makes the
   bucket, a service account, a Gemini key stored as a secret, and the
   budget alert. Settings can live in `deploy/gcp/config.sh` (git-ignored)
   as `GCP_PROJECT=…`, `BILLING_ACCOUNT=…` lines.

4. **Sign-in for testers (console, once).** IAP's built-in sign-in only
   admits accounts inside a Google Workspace organisation. Testers use
   ordinary Google accounts, so IAP needs its own OAuth client
   ([Google's guide](https://docs.cloud.google.com/iap/docs/oauth-client-creation)):
   - APIs & Services → OAuth consent screen: User type **External**, app
     name MyTutor, your email as support and developer contact. Leave it
     in Testing and add each tester's address under Test users (up to
     100), or publish it.
   - APIs & Services → Credentials → Create OAuth client ID → Web
     application. Add the redirect URI
     `https://iap.googleapis.com/v1/oauth/clientIds/<CLIENT_ID>:handleRedirect`.
   - Give the client to IAP from Terminal (the IAP page only shows
     Settings once the service exists):

     ```bash
     read -p "Client ID: " CID; read -s -p "Client secret: " CS; echo
     printf 'access_settings:\n  oauth_settings:\n    client_id: %s\n    client_secret: %s\n' "$CID" "$CS" > ~/iap.yaml
     gcloud iap settings set ~/iap.yaml --project=<project>; rm ~/iap.yaml; unset CS
     ```
5. Copy `deploy/gcp/families.example.json` to `deploy/gcp/families.json`,
   put in the real families and addresses.
6. Ship it:

   ```bash
   scripts/deploy-gcp.sh videos     # library videos + saved animations
   scripts/deploy-gcp.sh deploy     # prints the https://…run.app address
   scripts/deploy-gcp.sh families   # family list + IAP access
   ```

7. Open the address on the iPad in Safari and sign in with Google. No
   certificate to install.

## Everyday

```bash
scripts/deploy-gcp.sh deploy     # after pushing main: ship this checkout
scripts/deploy-gcp.sh families   # after editing families.json (no redeploy needed)
scripts/deploy-gcp.sh status     # address and who has access
scripts/deploy-gcp.sh logs       # last server log lines
```

To remove a family: take them out of `families.json`, run `families`, and
remove their IAP access with the command it prints. To delete a family's
data: `gcloud storage rm -r gs://<project>-data/families/<id>`.

## Costs

Cloud Run runs one small instance only while someone uses it and scales
to zero about 15 minutes later; the bucket costs cents a month. Gemini is
the real cost and shows on this project's bill separately from home use.
The budget alert only sends email; the daily minutes cap is what stops use.

Live copy (2026-11-24): project `mathonpaper`, https://mytutor-139864013496.us-west1.run.app
(`/healthz` answers 404 there: run.app reserves that path).

## Not checked yet

- That IAP passes the Live socket (`/ws`) through on Cloud Run. If it
  doesn't, the board shows "Disconnected" right after Start; fall back to
  a Cloud Run service without IAP plus a sign-in page in the app.
- A full session on the run.app address from an iPad.
