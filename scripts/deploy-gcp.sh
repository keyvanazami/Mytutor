#!/usr/bin/env bash
# MyTutor on Google Cloud for trusted testers (docs/gcp.md).
#
#   scripts/deploy-gcp.sh setup      # once: project, billing, APIs, bucket, Gemini key, budget
#   scripts/deploy-gcp.sh deploy     # build this checkout and ship it to Cloud Run
#   scripts/deploy-gcp.sh families   # upload deploy/gcp/families.json and let those people in
#   scripts/deploy-gcp.sh videos     # copy library videos + saved animations to the bucket
#   scripts/deploy-gcp.sh status     # address, IAP, who has access
#   scripts/deploy-gcp.sh logs       # recent server log lines
#
# Settings (environment, or deploy/gcp/config.sh which is git-ignored):
#   GCP_PROJECT       project id (default mytutor-testers; ids are global, pick another if taken)
#   GCP_REGION        default us-west1
#   BILLING_ACCOUNT   billing account id for setup (gcloud billing accounts list)
#   BUDGET_USD        monthly budget alert for setup (default 50; emails only, never stops spend)
#   DAILY_MINUTES     tutor minutes per family per day (default 60)
set -euo pipefail

cd "$(dirname "$0")/.."
[ -f deploy/gcp/config.sh ] && . deploy/gcp/config.sh

PROJECT="${GCP_PROJECT:-mytutor-testers}"
REGION="${GCP_REGION:-us-west1}"
SERVICE="mytutor"
BUCKET="${GCS_BUCKET:-$PROJECT-data}"
SA="mytutor-run@$PROJECT.iam.gserviceaccount.com"
BUDGET_USD="${BUDGET_USD:-50}"
DAILY_MINUTES="${DAILY_MINUTES:-60}"
FAMILIES_JSON="deploy/gcp/families.json"

g() { gcloud --project "$PROJECT" "$@"; }
say() { printf '\n== %s\n' "$*"; }
project_number() { g projects describe "$PROJECT" --format='value(projectNumber)'; }

setup() {
  : "${BILLING_ACCOUNT:?set BILLING_ACCOUNT (gcloud billing accounts list)}"
  if ! gcloud projects describe "$PROJECT" >/dev/null 2>&1; then
    say "Creating project $PROJECT"
    gcloud projects create "$PROJECT" --name="MyTutor testers"
    say "Linking billing"
    gcloud billing projects link "$PROJECT" --billing-account="$BILLING_ACCOUNT"
  else
    # A project made in the console already has billing; the billing API
    # check runs on gcloud's shared quota and often returns 429, so skip it.
    say "Using existing project $PROJECT (billing must already be on)"
  fi

  say "Turning on the APIs"
  g services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
    secretmanager.googleapis.com iap.googleapis.com storage.googleapis.com cloudresourcemanager.googleapis.com \
    generativelanguage.googleapis.com apikeys.googleapis.com billingbudgets.googleapis.com

  say "Bucket gs://$BUCKET (learner data, reports, videos)"
  g storage buckets describe "gs://$BUCKET" >/dev/null 2>&1 \
    || g storage buckets create "gs://$BUCKET" --location="$REGION" --uniform-bucket-level-access \
         --public-access-prevention

  say "Service account for the server"
  g iam service-accounts describe "$SA" >/dev/null 2>&1 \
    || g iam service-accounts create mytutor-run --display-name="MyTutor server"
  g storage buckets add-iam-policy-binding "gs://$BUCKET" --member="serviceAccount:$SA" \
    --role=roles/storage.objectAdmin >/dev/null

  say "Gemini API key for this project only (secret gemini-api-key)"
  if ! g secrets describe gemini-api-key >/dev/null 2>&1; then
    g services api-keys create --display-name="mytutor-cloud-run" \
      --api-target=service=generativelanguage.googleapis.com >/dev/null
    KEY_NAME=$(g services api-keys list --filter='displayName=mytutor-cloud-run' --format='value(name)' | head -1)
    g services api-keys get-key-string "$KEY_NAME" --format='value(keyString)' \
      | g secrets create gemini-api-key --data-file=- --replication-policy=automatic
  fi
  g secrets add-iam-policy-binding gemini-api-key --member="serviceAccount:$SA" \
    --role=roles/secretmanager.secretAccessor >/dev/null

  say "Budget alert at \$$BUDGET_USD a month (emails at 50%, 90%, 100%)"
  # The budgets API bills its calls to a quota project; use this one.
  if ! gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" --billing-project="$PROJECT" \
       --format='value(displayName)' | grep -qx "MyTutor testers"; then
    gcloud billing budgets create --billing-account="$BILLING_ACCOUNT" --billing-project="$PROJECT" \
      --display-name="MyTutor testers" \
      --budget-amount="${BUDGET_USD}USD" --filter-projects="projects/$(project_number)" \
      --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0 \
      || echo "!! Budget not created. Make it by hand: console.cloud.google.com/billing > Budgets & alerts."
  fi

  cat <<EOF

Setup done. One step must be done by hand in the Cloud console, once:
  IAP needs an OAuth consent screen (External) and an OAuth client for
  people outside an organisation. See docs/gcp.md, "Sign-in for testers".
Then: scripts/deploy-gcp.sh deploy
EOF
}

deploy() {
  say "Library index to the bucket"
  g storage cp animation_library/index.json "gs://$BUCKET/library/index.json"

  say "Building and deploying $SERVICE to $REGION"
  g run deploy "$SERVICE" --source . --region "$REGION" \
    --service-account "$SA" \
    --no-allow-unauthenticated --iap \
    --execution-environment gen2 \
    --cpu 1 --memory 1Gi --no-cpu-throttling \
    --min-instances 0 --max-instances 1 --concurrency 20 \
    --timeout 3600 --session-affinity \
    --add-volume name=data,type=cloud-storage,bucket="$BUCKET" \
    --add-volume-mount volume=data,mount-path=/data \
    --set-secrets GEMINI_API_KEY=gemini-api-key:latest \
    --set-env-vars "^@^FAMILY_HEADER=X-Goog-Authenticated-User-Email@FAMILIES_FILE=/data/families.json@FAMILIES_DIR=/data/families@ANIMATION_DIR=/data/animations@ANIMATION_LIBRARY_DIR=/data/library@DAILY_SESSION_MINUTES=$DAILY_MINUTES@SESSION_MAX_MINUTES=55@MAX_LIVE_SESSIONS=4@ANIMATION_CRITIC=0"

  say "Letting IAP call the service"
  g run services add-iam-policy-binding "$SERVICE" --region "$REGION" \
    --member="serviceAccount:service-$(project_number)@gcp-sa-iap.iam.gserviceaccount.com" \
    --role=roles/run.invoker >/dev/null
  status
}

families() {
  [ -f "$FAMILIES_JSON" ] || { echo "Write $FAMILIES_JSON first (copy deploy/gcp/families.example.json)."; exit 1; }
  python3 -m json.tool "$FAMILIES_JSON" >/dev/null
  say "Uploading the family list"
  g storage cp "$FAMILIES_JSON" "gs://$BUCKET/families.json"
  say "Letting these Google accounts through IAP"
  python3 -c 'import json,sys; [print(e) for f in json.load(open(sys.argv[1]))["families"] for e in f.get("emails", [])]' \
    "$FAMILIES_JSON" | while read -r email; do
      echo "  $email"
      g iap web add-iam-policy-binding --member="user:$email" --role=roles/iap.httpsResourceAccessor \
        --region="$REGION" --resource-type=cloud-run --service="$SERVICE" >/dev/null
    done
  echo "Done. Someone removed from the file can't use the app any more; to take away their IAP access too:"
  echo "  gcloud --project $PROJECT iap web remove-iam-policy-binding --member=user:EMAIL --role=roles/iap.httpsResourceAccessor --region=$REGION --resource-type=cloud-run --service=$SERVICE"
}

videos() {
  say "Library videos"
  # cp --no-clobber, not rsync: gcloud's rsync can fail on a new bucket
  # ("Unable to read file .../rsync_files/..."). Changed videos keep their
  # old copy; delete it in the bucket first to replace one.
  g storage cp --no-clobber --recursive 'animation_library/videos/*' "gs://$BUCKET/library/videos/"
  if [ -d data/animations ]; then
    say "Saved generated animations"
    g storage cp --no-clobber --recursive 'data/animations/*' "gs://$BUCKET/animations/"
  fi
}

status() {
  say "Service"
  g run services describe "$SERVICE" --region "$REGION" --format='value(status.url)'
  g run services describe "$SERVICE" --region "$REGION" | grep -i 'iap' || true
  say "People with access"
  g iap web get-iam-policy --region="$REGION" --resource-type=cloud-run --service="$SERVICE" \
    --format='value(bindings.members)' 2>/dev/null || true
}

logs() {
  g logging read "resource.type=cloud_run_revision AND resource.labels.service_name=$SERVICE" \
    --limit "${1:-80}" --format='value(timestamp,textPayload)' | sort
}

case "${1:-}" in
  setup|deploy|families|videos|status|logs) "$1" "${@:2}" ;;
  *) sed -n '2,17p' "$0"; exit 1 ;;
esac
