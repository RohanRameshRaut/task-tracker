#!/usr/bin/env bash
# One-command setup + dev runner (Linux/macOS). Backend :8000, frontend :5173.
set -euo pipefail
cd "$(dirname "$0")"

# --- Find a working Python 3.10+ -------------------------------------------
find_python() {
  PY=""
  for cand in python3.13 python3.12 python3.11 python3.10 python3 python; do
    if command -v "$cand" >/dev/null 2>&1 \
       && "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      PY="$cand"
      return 0
    fi
  done
  return 1
}
have_npm() { command -v npm >/dev/null 2>&1; }

# --- Install anything missing (macOS via Homebrew; Linux gets instructions) --
if ! find_python || ! have_npm; then
  if [ "$(uname -s)" = "Darwin" ] && command -v brew >/dev/null 2>&1; then
    find_python || { echo "Installing Python 3.12 with Homebrew..."; brew install python@3.12; }
    have_npm   || { echo "Installing Node.js with Homebrew...";     brew install node; }
    hash -r
  fi
fi

if ! find_python || ! have_npm; then
  echo
  echo "Python 3.10+ and Node.js 18+ (npm) are required."
  if [ "$(uname -s)" = "Darwin" ]; then
    echo "  Install Homebrew (https://brew.sh), then run: brew install python node"
    echo "  Or download from https://www.python.org/downloads/ and https://nodejs.org"
  else
    echo "  Debian/Ubuntu: sudo apt install python3 python3-venv nodejs npm"
    echo "  Fedora:        sudo dnf install python3 nodejs npm"
  fi
  echo "Then run ./start.sh again."
  exit 1
fi
echo "Using Python: $(command -v "$PY") ($("$PY" --version 2>&1))"

# --- Backend: venv + dependencies ------------------------------------------
# Remove a half-created venv from an earlier failed run.
if [ ! -x backend/.venv/bin/python ]; then
  rm -rf backend/.venv
  "$PY" -m venv backend/.venv || {
    echo "Could not create a virtual environment."
    echo "On Debian/Ubuntu, install it with: sudo apt install python3-venv"
    exit 1
  }
fi

# Reinstall only when requirements.txt changes.
STAMP=backend/.venv/.requirements.sha
CURRENT=$(cksum < backend/requirements.txt)
if [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$CURRENT" ]; then
  backend/.venv/bin/python -m pip install -q -r backend/requirements.txt
  echo "$CURRENT" > "$STAMP"
fi

# --- Frontend dependencies --------------------------------------------------
[ -d frontend/node_modules ] || npm install --prefix frontend

# --- Run both servers -------------------------------------------------------
echo "Backend  -> http://127.0.0.1:8000/docs"
echo "Frontend -> http://localhost:5173"

(cd backend && .venv/bin/python -m uvicorn app.main:app --reload --port 8000) &
BACKEND_PID=$!
trap 'kill $BACKEND_PID 2>/dev/null || true' EXIT INT TERM

# Open the browser once the dev server has had a moment to start.
(
  sleep 4
  if command -v open >/dev/null 2>&1; then open http://localhost:5173
  elif command -v xdg-open >/dev/null 2>&1; then xdg-open http://localhost:5173 >/dev/null 2>&1
  fi
) &

cd frontend && npm run dev