#!/bin/bash

# SportIQ-OS Google Cloud Run Deployment Script
# Ensure you are authenticated with Google Cloud (gcloud auth login)
# Ensure you have set your active project (gcloud config set project [PROJECT_ID])

PROJECT_ID=$(gcloud config get-value project)
if [ -z "$PROJECT_ID" ]; then
    echo "❌ Error: Google Cloud Project ID not set. Please run: gcloud config set project [YOUR_PROJECT_ID]"
    exit 1
fi

SERVICE_NAME="sportiq-os"
REGION="us-central1" # Change this if you prefer a different region

echo "🚀 Deploying $SERVICE_NAME to Google Cloud Run in $REGION..."

gcloud run deploy $SERVICE_NAME \
  --source . \
  --region $REGION \
  --allow-unauthenticated \
  --port 8000 \
  --min-instances 0 \
  --max-instances 2 \
  --memory 512Mi

echo "✅ Deployment complete!"
echo "Check your service at the URL provided above."
