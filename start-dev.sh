#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="/opt/homebrew/opt/node@24/bin:$PATH"
if [[ ! -x .venv/bin/python || ! -d frontend/node_modules ]]; then
  echo 'Install backend and frontend dependencies first.'; exit 1
fi
backend_pid=''; frontend_pid=''
cleanup(){
  [[ -z "$frontend_pid" ]] || kill "$frontend_pid" 2>/dev/null || true
  [[ -z "$backend_pid" ]] || kill "$backend_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
.venv/bin/python backend/manage.py runserver 127.0.0.1:8000 --noreload > database/backend-dev.log 2>&1 &
backend_pid=$!
(cd frontend && exec node node_modules/vite/bin/vite.js) > database/frontend-dev.log 2>&1 &
frontend_pid=$!
echo 'AgriVest is starting. Open http://127.0.0.1:5173 in your browser.'
echo 'Backend: http://127.0.0.1:8000 | Logs: database/backend-dev.log and database/frontend-dev.log'
echo 'Keep this terminal open. Press Ctrl+C to stop both development servers.'
while kill -0 "$backend_pid" 2>/dev/null && kill -0 "$frontend_pid" 2>/dev/null; do sleep 1; done
echo 'A development server stopped. Check the logs.'
exit 1
