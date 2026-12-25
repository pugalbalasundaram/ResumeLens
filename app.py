"""ResumeLens web UI — stdlib http.server, no dependencies.

Run:  python3 app.py [--port 8000]   then open http://localhost:8000
API:  POST /api/analyze  {"resume": "...", "job_description": "..."}
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from resumelens import analyze

STATIC = Path(__file__).parent / "static"
EXAMPLES = Path(__file__).parent / "examples"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload: dict) -> None:
        self._send(code, json.dumps(payload).encode(), "application/json")

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/health":
            self._json(200, {"status": "ok", "service": "ResumeLens"})
        elif self.path == "/api/sample":
            self._json(200, {
                "resume": (EXAMPLES / "sample_resume.txt").read_text(encoding="utf-8"),
                "job_description": (EXAMPLES / "sample_jd.txt").read_text(encoding="utf-8"),
            })
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/analyze":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            result = analyze(data.get("resume", ""), data.get("job_description", ""))
        except (ValueError, json.JSONDecodeError) as exc:
            return self._json(400, {"error": str(exc)})
        self._json(200, result)

    def log_message(self, *args) -> None:  # keep console quiet
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="ResumeLens web server")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"ResumeLens running at http://{args.host}:{args.port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
