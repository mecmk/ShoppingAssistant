#!/usr/bin/env bash
set -e

echo "==> Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

echo "==> Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt

echo "==> Setup complete!"
echo ""
echo "Next steps:"
echo "  1. cp .env.example .env  &&  edit .env with your ANTHROPIC_API_KEY"
echo "  2. source .venv/bin/activate"
echo "  3. python ingest.py          # scrape + embed products"
echo "  4. python main.py            # start the chatbot"
