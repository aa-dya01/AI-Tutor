"""Create the first AI Tutor administrator from a local terminal.

Run: python create_admin.py
This utility is intentionally not exposed on the public registration page.
"""
import getpass

from database.db import create_user, get_user_by_email, get_user_by_username, init_db
from utils.helpers import hash_password, validate_email, validate_password, validate_username


def main() -> None:
    init_db(seed=True)
    print("Create AI Tutor administrator account")
    name = input("Full name: ").strip()
    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass.getpass("Password: ")
    ok, message = validate_username(username)
    if not ok:
        raise SystemExit(message)
    ok, message = validate_email(email)
    if not ok:
        raise SystemExit(message)
    ok, message = validate_password(password)
    if not ok:
        raise SystemExit(message)
    if len(name) < 2:
        raise SystemExit("Full name must contain at least two characters.")
    if get_user_by_username(username) or get_user_by_email(email):
        raise SystemExit("That username or email already exists.")
    create_user(username, email, hash_password(password), name, role="admin")
    print("Administrator created. Sign in through the normal AI Tutor login page.")


if __name__ == "__main__":
    main()
