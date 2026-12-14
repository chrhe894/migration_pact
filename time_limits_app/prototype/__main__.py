"""Run the demo: py -m prototype [--port 8080] [--reset] [--db FILE]"""
import argparse
import sys

from .web import run


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    p = argparse.ArgumentParser(prog="prototype", description="Tidsfristtjänsten (demo)")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--reset", action="store_true", help="återställ till startläget")
    p.add_argument("--db", help="SQLite-fil (standard prototype/prototype.db)")
    a = p.parse_args()
    run(a.port, a.db, a.reset)
    return 0


sys.exit(main())
