#!/usr/bin/env bash
set -e
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
echo "Setup concluído. Execute: source .venv/bin/activate && python backend/app.py"
