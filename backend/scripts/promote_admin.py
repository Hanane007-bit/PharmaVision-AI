"""Promote an existing application account to the administrator role.

Run this command from a trusted operator shell only. It never creates accounts
and does not accept a role from HTTP clients.
"""

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

sys.path.insert(0, str(BACKEND_DIR))

from database import SessionLocal, User, initialize_database  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Promote an existing account to catalogue administrator.")
    parser.add_argument("email", help="E-mail address of the existing application account.")
    args = parser.parse_args()
    email = args.email.strip().lower()

    initialize_database()
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == email).one_or_none()
        if not user:
            print("No account was found for this e-mail. Create the account first.", file=sys.stderr)
            return 1
        if user.role == "admin":
            print(f"{user.email} is already an administrator.")
            return 0
        user.role = "admin"
        db.commit()
        print(f"{user.email} is now an administrator.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
