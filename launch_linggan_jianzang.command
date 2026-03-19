#!/bin/zsh

set -euo pipefail

PROJECT_DIR="/Users/liushiyang/Desktop/linggan-jianzang"
cd "$PROJECT_DIR"

if [ -x "$PROJECT_DIR/.venv/bin/python" ]; then
  PYTHON_BIN="$PROJECT_DIR/.venv/bin/python"
else
  PYTHON_BIN="python3"
fi

export PYTHONPATH="$PROJECT_DIR/src"

if [ "$#" -eq 0 ]; then
  PORT="$("$PYTHON_BIN" - <<'PY'
import socket

for port in range(8765, 8796):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            continue
        print(port)
        break
else:
    raise SystemExit("没有找到可用端口（8765-8795）")
PY
)"

  (
    sleep 1
    open "http://127.0.0.1:${PORT}/?days=7"
  ) &

  "$PYTHON_BIN" -m linggan_clipboard ui --no-open --port "$PORT"
else
  "$PYTHON_BIN" -m linggan_clipboard ui "$@"
fi
