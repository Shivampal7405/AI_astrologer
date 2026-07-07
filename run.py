"""
run.py — Production-grade server launcher for Kundali Intelligence API.

Usage:
    python run.py                  # default (localhost:8000, reload ON)
    python run.py --host 0.0.0.0  # expose to network
    python run.py --port 9000     # custom port
    python run.py --no-reload     # disable hot-reload (use in prod)
"""

import argparse
import uvicorn


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Kundali Intelligence API Server")
    parser.add_argument("--host",      default="localhost", help="Bind host (default: localhost)")
    parser.add_argument("--port",      default=8001, type=int, help="Bind port (default: 8001)")
    parser.add_argument("--no-reload", action="store_true", help="Disable hot-reload (use in production)")
    parser.add_argument("--log-level", default="info", choices=["debug", "info", "warning", "error"],
                        help="Uvicorn log level (default: info)")
    return parser.parse_args()


def main():
    args = parse_args()
    reload = not args.no_reload

    print()
    print("=" * 60)
    print("  Kundali Intelligence API — Starting Up")
    print("=" * 60)
    print(f"  Host:    {args.host}:{args.port}")
    print(f"  Docs:    http://{args.host}:{args.port}/docs")
    print(f"  Health:  http://{args.host}:{args.port}/api/v1/health")
    print(f"  Chat:    POST http://{args.host}:{args.port}/api/v1/chat")
    print(f"  Chart:   POST http://{args.host}:{args.port}/api/v1/generate-chart")
    print(f"  Reload:  {'ON' if reload else 'OFF (production mode)'}")
    print("=" * 60)
    print()

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=reload,
        log_level=args.log_level,
        workers=1,          
    )


if __name__ == "__main__":
    main()
