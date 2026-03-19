from __future__ import annotations

import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .clipboard import DEFAULT_CLIPBOARD_HISTORY_PATH, build_dashboard_payload


STATIC_DIR = Path(__file__).with_name("static") / "clipboard_ui"


def _read_static_file(name: str) -> bytes:
    return (STATIC_DIR / name).read_bytes()


def create_handler(history_file: Path) -> type[BaseHTTPRequestHandler]:
    class ClipboardUIHandler(BaseHTTPRequestHandler):
        def _send_bytes(self, content: bytes, content_type: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def _send_json(self, payload: dict[str, object], status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(body, "application/json; charset=utf-8", status=status)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._send_bytes(_read_static_file("index.html"), "text/html; charset=utf-8")
                return
            if parsed.path == "/app.css":
                self._send_bytes(_read_static_file("app.css"), "text/css; charset=utf-8")
                return
            if parsed.path == "/app.js":
                self._send_bytes(_read_static_file("app.js"), "application/javascript; charset=utf-8")
                return
            if parsed.path == "/api/dashboard":
                query = parse_qs(parsed.query)
                days = int(query.get("days", ["7"])[0])
                limit = int(query.get("limit", ["50"])[0])
                keywords = int(query.get("keywords", ["12"])[0])
                self._send_json(
                    build_dashboard_payload(
                        path=history_file,
                        days=days,
                        limit=limit,
                        keyword_limit=keywords,
                    )
                )
                return
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

        def log_message(self, format: str, *args: object) -> None:
            return

    return ClipboardUIHandler


def launch_clipboard_ui(
    history_file: Path = DEFAULT_CLIPBOARD_HISTORY_PATH,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
    initial_days: int = 7,
) -> None:
    server = ThreadingHTTPServer((host, port), create_handler(history_file))
    url = f"http://{host}:{port}/?days={initial_days}"
    print(f"灵感剪藏已启动: {url}")
    print(f"历史文件: {history_file}")
    print("按 Ctrl+C 停止")

    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已关闭灵感剪藏")
    finally:
        server.server_close()
