import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.request import Request, urlopen


DEFAULT_URLS = [
    "https://jailbreak-1.onrender.com",
    "https://chapacommunituy.onrender.com",
    "https://pubg-analyzer.onrender.com",
    "http://tiktok-community.onrender.com",
]
DEFAULT_INTERVAL_SECONDS = 60
DEFAULT_TIMEOUT_SECONDS = 15


def load_urls() -> list[str]:
    raw_urls = os.getenv("PING_URLS", "")
    if raw_urls.strip():
        return [url.strip() for url in raw_urls.split(",") if url.strip()]
    return DEFAULT_URLS


def load_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        print(f"[{utc_now()}] Invalid {name}={value!r}; using {default}.", flush=True)
        return default


def ping(url: str) -> None:
    timeout_seconds = load_int("TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS)
    req = Request(url, method="GET", headers={"User-Agent": "PythonKeepAlive/1.0"})
    with urlopen(req, timeout=timeout_seconds) as response:
        status = getattr(response, "status", "unknown")
        print(f"[{utc_now()}] OK {status} {url}", flush=True)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def run_ping_loop() -> None:
    urls = load_urls()
    interval_seconds = load_int("INTERVAL_SECONDS", DEFAULT_INTERVAL_SECONDS)
    print(
        f"Starting keep-alive ping to {len(urls)} URLs every {interval_seconds} seconds.",
        flush=True,
    )
    while True:
        for url in urls:
            try:
                ping(url)
            except URLError as exc:
                print(f"[{utc_now()}] ERROR {url} {exc}", flush=True)
            except Exception as exc:
                print(f"[{utc_now()}] ERROR {url} {type(exc).__name__}: {exc}", flush=True)
        time.sleep(interval_seconds)


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = (
            "keep-alive runner is healthy\n"
            f"time={utc_now()}\n"
            f"urls={len(load_urls())}\n"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return


def run_web_server() -> None:
    port = int(os.getenv("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
    print(f"[{utc_now()}] Health server listening on 0.0.0.0:{port}", flush=True)
    server.serve_forever()


def main() -> None:
    ping_thread = threading.Thread(target=run_ping_loop, daemon=True)
    ping_thread.start()
    try:
        run_web_server()
    except KeyboardInterrupt:
        print("\nStopped by user.", flush=True)


if __name__ == "__main__":
    main()
