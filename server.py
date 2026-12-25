"""Standalone HTTP server wrapper for Railway/Docker (reuses api/index.py handler)."""
from __future__ import annotations

from http.server import ThreadingHTTPServer
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
API_DIR = ROOT / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from index import handler  # noqa: E402


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer((host, port), handler)
    print(f"Locket DoH server listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
