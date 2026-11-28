"""CLI management helper for initializing database and creating accounts."""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config
from backend.models.database import init_db
from backend.models.user import create_user
from backend.utils.validators import validate_registration_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="NEXUS OS 2.0 Management CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Initialize SQLite database schema")

    cu = sub.add_parser("create-user", help="Create a user account interactively or via flags")
    cu.add_argument("--username", required=True)
    cu.add_argument("--email", required=True)
    cu.add_argument("--full-name", required=True)
    cu.add_argument("--password", help="Password (if omitted, prompted securely)")
    cu.add_argument("--role", default="admin", choices=["admin", "operator", "viewer"])

    args = parser.parse_args()
    init_db(Config.DATABASE_PATH)

    if args.command == "init-db":
        print(f"Database initialized at {Config.DATABASE_PATH}")
        return 0

    if args.command == "create-user":
        password = args.password or getpass.getpass("Enter password: ")
        ok, err = validate_registration_payload({
            "username": args.username,
            "email": args.email,
            "full_name": args.full_name,
            "password": password,
        })
        if not ok:
            print(f"Error: {err}", file=sys.stderr)
            return 1
        user = create_user(
            username=args.username,
            email=args.email,
            full_name=args.full_name,
            password=password,
            role=args.role,
            db_path=Config.DATABASE_PATH,
        )
        print(f"Created user '{user['username']}' (role={user['role']})")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
