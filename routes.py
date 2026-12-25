"""
routes.py — HTTP routing only.

This file decides which URL goes where. It contains no health-check
logic; that lives in checks/ and monitor.py.

URLs:
  GET  /                  dashboard page
  GET  /static/<file>     css / js files
  GET  /api/health        {"ok": true, ...}  (is the server alive?)
  GET  /api/cameras       all cameras + summary counts
  GET  /api/history       latest status changes (?limit=30)
  POST /api/simulate      {"camera_id": "cam-1", "scene": "covered"}
  POST /api/demo          {"enabled": true/false}  (auto demo mode)
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import config
import database
import simulator
from cameras import now_iso

STATIC_DIR = os.path.join(config.BASE_DIR, "static")

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
}


def make_handler(registry, monitor, db_path=None):
    """Build a request-handler class bound to our registry + monitor."""

    class Handler(BaseHTTPRequestHandler):
        # Keep the terminal quiet (no log line per request).
        def log_message(self, format, *args):
            pass

        # ---- helpers -------------------------------------------------
        def send_json(self, data, status=200):
            body = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_file(self, path):
            if not os.path.isfile(path):
                self.send_json({"error": "Not found"}, status=404)
                return
            extension = os.path.splitext(path)[1].lower()
            with open(path, "rb") as file:
                body = file.read()
            self.send_response(200)
            self.send_header(
                "Content-Type", CONTENT_TYPES.get(extension, "application/octet-stream")
            )
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def read_json_body(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            try:
                return json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return {}

        # ---- GET ------------------------------------------------------
        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/" or path == "/index.html":
                self.send_file(os.path.join(STATIC_DIR, "dashboard.html"))
                return

            if path.startswith("/static/"):
                # Only plain file names from the static folder (no "..").
                name = os.path.basename(path)
                self.send_file(os.path.join(STATIC_DIR, name))
                return

            if path == "/api/health":
                self.send_json(
                    {
                        "ok": True,
                        "service": "camera-health-monitor",
                        "time": now_iso(),
                        "cameras": len(registry.all()),
                        "demo_enabled": monitor.demo_enabled,
                    }
                )
                return

            if path == "/api/cameras":
                cameras = [camera.to_dict() for camera in registry.all()]
                summary = {"total": len(cameras), "healthy": 0, "warning": 0, "problem": 0}
                for camera in cameras:
                    summary[camera["status"]] += 1
                self.send_json(
                    {
                        "cameras": cameras,
                        "summary": summary,
                        "demo_enabled": monitor.demo_enabled,
                        "scenes": simulator.SCENES,
                        "time": now_iso(),
                    }
                )
                return

            if path == "/api/history":
                query = parse_qs(parsed.query)
                try:
                    limit = int(query.get("limit", ["30"])[0])
                except ValueError:
                    limit = 30
                limit = max(1, min(limit, 200))
                self.send_json({"history": database.get_history(limit, db_path=db_path)})
                return

            self.send_json({"error": "Not found", "path": path}, status=404)

        # ---- POST -----------------------------------------------------
        def do_POST(self):
            path = urlparse(self.path).path
            body = self.read_json_body()

            if path == "/api/simulate":
                camera_id = body.get("camera_id")
                scene = body.get("scene")
                if monitor.set_scene(camera_id, scene):
                    camera = registry.get(camera_id)
                    self.send_json({"ok": True, "camera": camera.to_dict()})
                else:
                    self.send_json(
                        {
                            "ok": False,
                            "error": "Unknown camera_id or scene",
                            "scenes": simulator.SCENES,
                        },
                        status=400,
                    )
                return

            if path == "/api/demo":
                monitor.demo_enabled = bool(body.get("enabled"))
                self.send_json({"ok": True, "demo_enabled": monitor.demo_enabled})
                return

            self.send_json({"error": "Not found", "path": path}, status=404)

    return Handler


def make_server(registry, monitor, port=None, db_path=None):
    """Create (but do not start) the HTTP server."""
    handler = make_handler(registry, monitor, db_path=db_path)
    return ThreadingHTTPServer((config.HOST, port or config.PORT), handler)
