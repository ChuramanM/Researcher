#!/bin/bash
# deploy.sh — Deploy literature review pipeline to Google Cloud Run
# Run this ONCE from your project folder to set everything up.
#
# Prerequisites:
#   1. gcloud CLI installed: https://cloud.google.com/sdk/docs/install
#   2. service_account.json in this folder
#   3. DRIVE_FOLDER_ID set in upload_to_drive.py
#   4. Your ANTHROPIC_API_KEY ready

set -e  # Stop on any error

# ─── CONFIGURE THESE ──────────────────────────────────────────────────────────
PROJECT_ID="phd-literature-review"        # Your GCP project name (no spaces)
REGION="us-central1"                       # Cloud region
SERVICE_NAME="literature-review"          # Cloud Run service name
TIMEZONE="America/New_York"               # Your local timezone for 8am scheduling
                                           # Find yours: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones
# ──────────────────────────────────────────────────────────────────────────────

echo "=================================================="
echo " PhD Literature Review — Cloud Deployment"
echo "=================================================="

# Step 1: Authenticate
echo ""
echo "Step 1: Authenticating with Google Cloud..."
gcloud auth login
gcloud config set project $PROJECT_ID 2>/dev/null || gcloud projects create $PROJECT_ID
gcloud config set project $PROJECT_ID

# Step 2: Enable required APIs
echo ""
echo "Step 2: Enabling Google Cloud APIs..."
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  cloudscheduler.googleapis.com \
  drive.googleapis.com

# Step 3: Read API key and service account
echo ""
echo "Step 3: Reading credentials..."
if [ ! -f "service_account.json" ]; then
  echo "ERROR: service_account.json not found in current directory."
  echo "Download it from: GCP Console → IAM → Service Accounts → Keys → Add Key → JSON"
  exit 1
fi
SERVICE_ACCOUNT_JSON=$(cat service_account.json)

read -p "Enter your Anthropic API key: " ANTHROPIC_API_KEY
if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "ERROR: Anthropic API key cannot be empty."
  exit 1
fi

# Step 4: Deploy to Cloud Run
echo ""
echo "Step 4: Deploying to Google Cloud Run..."
gcloud run deploy $SERVICE_NAME \
  --source . \
  --region $REGION \
  --platform managed \
  --no-allow-unauthenticated \
  --set-env-vars "ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY" \
  --set-env-vars "GOOGLE_SERVICE_ACCOUNT_JSON=$SERVICE_ACCOUNT_JSON" \
  --memory 1Gi \
  --timeout 900

# Step 5: Get the service URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME \
  --region $REGION \
  --format "value(status.url)")
echo ""
echo "✓ Cloud Run deployed at: $SERVICE_URL"

# Step 6: Create service account for Cloud Scheduler to invoke Cloud Run
echo ""
echo "Step 5: Setting up Cloud Scheduler..."
SCHEDULER_SA="scheduler-invoker"
SCHEDULER_SA_EMAIL="$SCHEDULER_SA@$PROJECT_ID.iam.gserviceaccount.com"

gcloud iam service-accounts create $SCHEDULER_SA \
  --display-name "Cloud Scheduler Invoker" 2>/dev/null || true

gcloud run services add-iam-policy-binding $SERVICE_NAME \
  --region $REGION \
  --member "serviceAccount:$SCHEDULER_SA_EMAIL" \
  --role "roles/run.invoker"

# Step 7: Create the weekly schedule (every Monday at 8am)
echo ""
echo "Step 6: Creating Monday 8:00 AM schedule..."
gcloud scheduler jobs create http weekly-literature-review \
  --schedule="0 8 * * 1" \
  --uri="$SERVICE_URL" \
  --http-method=POST \
  --oidc-service-account-email="$SCHEDULER_SA_EMAIL" \
  --time-zone="$TIMEZONE" \
  --attempt-deadline=900s \
  --description="Weekly PhD literature review — every Monday at 8am" \
  2>/dev/null || \
gcloud scheduler jobs update http weekly-literature-review \
  --schedule="0 8 * * 1" \
  --uri="$SERVICE_URL" \
  --http-method=POST \
  --oidc-service-account-email="$SCHEDULER_SA_EMAIL" \
  --time-zone="$TIMEZONE"

echo ""
echo "=================================================="
echo " ✓ DEPLOYMENT COMPLETE"
echo "=================================================="
echo ""
echo "  Service URL : $SERVICE_URL"
echo "  Schedule    : Every Monday at 8:00 AM ($TIMEZONE)"
echo "  Drive output: Check your 'Literature Reviews' folder"
echo ""
echo "  To test RIGHT NOW (won't wait until Monday):"
echo "  gcloud scheduler jobs run weekly-literature-review"
echo ""
echo "  To view logs:"
echo "  gcloud run services logs read $SERVICE_NAME --region $REGION"
echo ""
