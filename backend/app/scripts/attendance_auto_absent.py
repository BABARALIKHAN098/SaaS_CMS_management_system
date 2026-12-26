import argparse
import time

from app.attendance.worker import run_once
from app.core.database import SessionLocal


def main():
    parser = argparse.ArgumentParser(
        description="Process overdue attendance and lock expired sessions"
    )
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    while True:
        try:
            with SessionLocal() as db:
                totals = run_once(db)
            print("Attendance processing", totals, flush=True)
            if args.once:
                return int(bool(totals["failed"]))
        except Exception as exc:
            print("Attendance worker unavailable", type(exc).__name__, flush=True)
            if args.once:
                return 1
        time.sleep(900)


if __name__ == "__main__":
    raise SystemExit(main())
