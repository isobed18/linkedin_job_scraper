#!/bin/bash
# start.sh - Quickstart script for LinkedIn Job Scraper & n8n pipeline

echo "🚀 Starting LinkedIn Job Automation Setup..."

# 1. Create Python Virtual Environment
if [ ! -d "venv" ]; then
    echo "📦 Creating Python virtual environment..."
    python3 -m venv venv
fi

# 2. Install Requirements
echo "📥 Installing dependencies..."
source venv/bin/activate
pip install -q -r requirements.txt
pip install -q pypdf

# 3. Start Trigger API Server in the background
echo "🌐 Starting Flask Trigger API..."
nohup python3 trigger.py > trigger_api.log 2>&1 &
echo "✅ Trigger API running on port 8000."

# 4. Start n8n
echo "🤖 Starting n8n via Docker Compose..."
docker compose up -d

echo "============================================================"
echo "🎉 SYSTEM IS RUNNING!"
echo "👉 n8n Dashboard : http://localhost:5678"
echo "👉 Trigger API   : http://localhost:8000/status"
echo ""
echo "Note: Make sure to import n8n_workflow_en.json into n8n."
echo "If this is your very first time running the scraper,"
echo "run 'python3 linkedin.py' manually to log into LinkedIn."
echo "============================================================"
