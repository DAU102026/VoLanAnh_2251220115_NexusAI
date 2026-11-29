#!/usr/bin/env bash
# ==============================================================================
# NEXUS AI - PRODUCTION BUILD & DEPLOYMENT SCRIPT (RENDER CLOUD / UBUNTU)
# ==============================================================================
set -o errexit

echo "==> [1/5] Installing Python dependencies from requirements.txt..."
pip install --upgrade pip
pip install -r requirements.txt

# Lưu trình duyệt Playwright ngay trong thư mục dự án vì Render không giữ ~/.cache giữa build và runtime
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$(pwd)/.playwright-browsers}"
echo "==> [2/5] Installing Playwright Chromium engine into $PLAYWRIGHT_BROWSERS_PATH..."
playwright install --with-deps chromium || playwright install chromium

echo "==> [3/5] Collecting static assets via WhiteNoise..."
python backend/manage.py collectstatic --no-input

echo "==> [4/5] Applying database schema migrations (Persistent MySQL 8.0)..."
python backend/manage.py migrate

echo "==> [5/5] Seeding demo data if database is empty..."
python backend/manage.py seed_demo_data

echo "==> [BUILD COMPLETE] NexusAI is ready to start!"
