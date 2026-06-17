"""
export.py  --  export emotion data from the database

Usage:
  python export.py                     # export ALL sessions, both formats
  python export.py --session 2         # export only session 2
  python export.py --format csv        # CSV only
  python export.py --format json       # JSON only
  python export.py --session 2 --format csv
"""

import argparse
from src.exporter import export_csv, export_json


def main() -> None:
    parser = argparse.ArgumentParser(description="Export emotion DB to CSV / JSON")
    parser.add_argument("--session", type=int, default=None,
                        help="Session ID to export (default: all sessions)")
    parser.add_argument("--format", choices=["csv", "json", "both"], default="both",
                        help="Output format (default: both)")
    args = parser.parse_args()

    sid = args.session
    fmt = args.format

    print()
    try:
        if fmt in ("csv", "both"):
            path = export_csv(session_id=sid)
            print(f"  CSV  -> {path}")

        if fmt in ("json", "both"):
            path = export_json(session_id=sid)
            print(f"  JSON -> {path}")

    except ValueError as e:
        print(f"  [ERROR] {e}")
    print()


if __name__ == "__main__":
    main()
