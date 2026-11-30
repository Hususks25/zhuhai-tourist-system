#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."

echo ""
echo "  ================================================"
echo "   Zhuhai Culture & Tourism Data System / Frontend"
echo "  ================================================"
echo ""

if ! command -v node >/dev/null 2>&1; then
  echo "  [X] Node.js not found. Install Node.js 18+ first: https://nodejs.org/"
  exit 1
fi

if [ ! -d node_modules ]; then
  echo "  [1/2] Installing dependencies (first run, 1-3 min)..."
  npm install
  echo ""
fi

echo "  [2/2] Starting dev server: http://localhost:5180"
echo "        Press Ctrl+C to stop."
echo ""
( sleep 4; (command -v open >/dev/null && open http://localhost:5180) || (command -v xdg-open >/dev/null && xdg-open http://localhost:5180) ) >/dev/null 2>&1 &
npm run dev
