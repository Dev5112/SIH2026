"""
SportIQ-OS One-Click Master Server Launcher
Runs FastAPI backend, AI microservice, WebSocket telemetry, and serves the frontend.
"""

import sys
import io

if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import uvicorn

if __name__ == "__main__":
    print("=" * 70)
    print("  [+] SPORTIQ-OS | INTELLIGENT SPORTS INFRASTRUCTURE OS")
    print("  SIH SOAIDEATHON-S5 | PRODUCTION-GRADE MASTER PLATFORM")
    print("=" * 70)
    print("  [*] Starting Unified Intelligence Server...")
    print("  [*] Web Dashboard:   http://127.0.0.1:8000")
    print("  [*] WebSocket Feed:  ws://127.0.0.1:8000/ws/telemetry")
    print("  [*] OpenAPI Specs:   http://127.0.0.1:8000/docs")
    print("=" * 70)
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=False)
