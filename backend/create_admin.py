"""Helper script to create or promote an ADMIN user for local testing."""
import argparse

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an ADMIN user.")
    parser.add_argument("--name", required=True, help="Admin full name")
    parser.add_argument("--email", required=True, help="Admin email address")
    parser.add_argument("--password", required=True, help="Admin password (min 6 chars)")
    args = parser.parse_args()

    email = args.email.strip().lower()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.role = "ADMIN"
            user.password_hash = hash_password(args.password)
            db.commit()
            print(f"Updated existing user '{email}' to ADMIN.")
        else:
            user = User(
                name=args.name.strip(),
                email=email,
                password_hash=hash_password(args.password),
                role="ADMIN",
            )
            db.add(user)
            db.commit()
            print(f"Created ADMIN user '{email}'.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
