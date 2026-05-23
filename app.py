from __future__ import annotations

import os
import platform
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html import escape

from flask import Flask, Response, jsonify, request


APP_NAME = os.getenv("APP_NAME", "Render Starter Python")
STARTED_AT = datetime.now(timezone.utc)


@dataclass
class AppState:
    """Small in-memory state that is safe for one-process starter deployments."""

    lock: threading.Lock = field(default_factory=threading.Lock)
    total_requests: int = 0
    page_views: int = 0
    health_checks: int = 0
    last_path: str = "/"

    def record(self, path: str) -> None:
        with self.lock:
            self.total_requests += 1
            self.last_path = path
            if path == "/":
                self.page_views += 1
            if path == "/healthz":
                self.health_checks += 1

    def snapshot(self) -> dict[str, object]:
        with self.lock:
            return {
                "total_requests": self.total_requests,
                "page_views": self.page_views,
                "health_checks": self.health_checks,
                "last_path": self.last_path,
            }


state = AppState()
app = Flask(__name__)


@app.before_request
def count_request() -> None:
    state.record(request.path)


def uptime_seconds() -> int:
    return int((datetime.now(timezone.utc) - STARTED_AT).total_seconds())


def human_duration(seconds: int) -> str:
    days, remainder = divmod(seconds, 86_400)
    hours, remainder = divmod(remainder, 3_600)
    minutes, seconds = divmod(remainder, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or parts:
        parts.append(f"{hours}h")
    if minutes or parts:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return " ".join(parts)


def service_info() -> dict[str, object]:
    stats = state.snapshot()
    seconds = uptime_seconds()
    return {
        "name": APP_NAME,
        "status": "ok",
        "started_at": STARTED_AT.isoformat(),
        "uptime_seconds": seconds,
        "uptime": human_duration(seconds),
        "python": platform.python_version(),
        "render_service": os.getenv("RENDER_SERVICE_NAME", "local-dev"),
        **stats,
    }


def card(title: str, value: str, detail: str) -> str:
    return f"""
        <section class="card">
            <p>{escape(title)}</p>
            <strong>{escape(value)}</strong>
            <span>{escape(detail)}</span>
        </section>
    """

def page_html(info: dict[str, object]) -> str:
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    service = str(info["render_service"])
    return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="color-scheme" content="light dark">
    <title>{escape(APP_NAME)}</title>
    <style>
        :root {{
            --bg: #f7f7f4; --text: #1e2420; --muted: #5d675f;
            --panel: #ffffff; --line: #d9ddd7; --accent: #176b87;
        }}
        @media (prefers-color-scheme: dark) {{
            :root {{
                --bg: #111614; --text: #edf2ee; --muted: #a8b3ad;
                --panel: #1a211e; --line: #303934; --accent: #72d0f4;
            }}
        }}
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0; min-height: 100vh; background: var(--bg); color: var(--text);
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}
        main {{
            width: min(960px, calc(100% - 32px)); margin: 0 auto; padding: 56px 0;
        }}
        header {{ display: grid; gap: 16px; margin-bottom: 28px; }}
        .status {{
            width: fit-content; border: 1px solid var(--line); border-radius: 999px;
            padding: 7px 12px; color: var(--accent); background: var(--panel);
            font-weight: 700; font-size: 0.9rem;
        }}
        h1 {{ margin: 0; font-size: clamp(2.1rem, 6vw, 4.75rem); line-height: 0.95; }}
        .lede {{
            max-width: 720px; margin: 0; color: var(--muted);
            font-size: 1.08rem; line-height: 1.7;
        }}
        .grid {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 12px; margin: 30px 0;
        }}
        .card {{
            min-height: 142px; display: grid; align-content: space-between; gap: 12px;
            padding: 18px; border: 1px solid var(--line); border-radius: 8px;
            background: var(--panel);
        }}
        .card p, .card span {{ margin: 0; color: var(--muted); }}
        .card strong {{ font-size: 1.7rem; overflow-wrap: anywhere; }}
        footer {{ border-top: 1px solid var(--line); padding-top: 20px; color: var(--muted); line-height: 1.7; }}
        a {{ color: var(--accent); font-weight: 700; }}
        code {{
            padding: 2px 6px; border: 1px solid var(--line); border-radius: 6px;
            background: var(--panel); color: var(--text);
        }}
    </style>
</head>
<body>
    <main>
        <header>
            <div class="status">Live service: {escape(str(info["status"]).upper())}</div>
            <h1>{escape(APP_NAME)}</h1>
            <p class="lede">
                A tiny public Python web service designed for Render's starter web service tier:
                no database, no scheduled jobs, no queues, and a predictable memory footprint.
            </p>
        </header>
        <div class="grid">
            {card("Uptime", str(info["uptime"]), "Time since the app process started")}
            {card("Requests", str(info["total_requests"]), "Total requests handled in memory")}
            {card("Service", service, "Render service name or local-dev")}
            {card("Python", str(info["python"]), "Runtime version")}
        </div>
        <footer>
            Generated at {escape(generated)}.
            Machine-readable status is available at <a href="/healthz"><code>/healthz</code></a>.
        </footer>
    </main>
</body>
</html>"""


@app.get("/")
def home() -> Response:
    return Response(page_html(service_info()), mimetype="text/html")


@app.get("/healthz")
def healthz() -> Response:
    return jsonify(service_info())


@app.errorhandler(404)
def not_found(_: Exception) -> tuple[Response, int]:
    payload = {"error": "not_found", "message": "Try / or /healthz."}
    return jsonify(payload), 404


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
