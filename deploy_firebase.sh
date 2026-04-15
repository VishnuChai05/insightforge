#!/usr/bin/env bash
# =============================================================
# Project Prism — Firebase Hosting Deployment Script
# Run from the insightforge/ directory
# =============================================================
set -euo pipefail

FIREBASE_PROJECT="project-prism-mosaic"

echo "================================================"
echo " Project Prism — Firebase Hosting Deployment"
echo " Project: $FIREBASE_PROJECT"
echo "================================================"
echo ""

# Step 1: Build Next.js frontend
echo "[1/3] Building Next.js frontend (static export)..."
cd web
npm run build
cd ..

echo "  ✅ Static export generated at web/out/"

# Step 2: Set Firebase project
echo "[2/3] Configuring Firebase project..."
firebase use "$FIREBASE_PROJECT" 2>/dev/null || firebase use --add

# Step 3: Deploy to Firebase Hosting
echo "[3/3] Deploying to Firebase Hosting..."
firebase deploy --only hosting

HOSTING_URL=$(firebase hosting:channel:list 2>/dev/null | grep "live" | awk '{print $2}' || echo "https://$FIREBASE_PROJECT.web.app")

echo ""
echo "================================================"
echo " ✅ Firebase Hosting deployment complete!"
echo " Live URL: https://$FIREBASE_PROJECT.web.app"
echo " Alt URL:  https://$FIREBASE_PROJECT.firebaseapp.com"
echo "================================================"
