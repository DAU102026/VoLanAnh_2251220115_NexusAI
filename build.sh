#!/usr/bin/env bash
# ==============================================================================
# NEXUS AI - PRODUCTION BUILD & DEPLOYMENT SCRIPT (RENDER CLOUD / UBUNTU)
# ==============================================================================
set -o errexit

echo "==> [1/4] Installing Python dependencies from requirements.txt..."
pip install --upgrade pip
pip install -r requirements.txt

echo "==> [2/4] Installing Playwright Chromium engine & system dependencies..."
playwright install --with-deps chromium

echo "==> [3/4] Collecting static assets via WhiteNoise..."
python backend/manage.py collectstatic --no-input

echo "==> [4/4] Applying database schema migrations..."
python backend/manage.py migrate

echo "==> [BUILD COMPLETE] NexusAI is ready to start!"
