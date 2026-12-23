"""Helper script to create an ADMIN user or promote an existing user to ADMIN."""

import argparse

from app.core.security import hash_password
from app.database.base import Base
from app.database.connection import SessionLocal, engine, ensure_pgvector_extension
from app.models.role import Role
from app.models.user import User
from app.repositories.user_repository import UserRepository


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create an ADMIN account or promote an existing user to ADMIN."
    )
    parser.add_argument("--username", required=True, help="Username for the admin account")
    parser.add_argument("--email", help="Email address (required when creating a new user)")
    parser.add_argument("--password", help="Password (required when creating a new user)")
    args = parser.parse_args()

    ensure_pgvector_extension()
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        user_repo = UserRepository(db)
        existing = user_repo.find_by_username(args.username)

        if existing is not None:
            user_repo.update_role(existing, Role.ADMIN)
            print(f"Promoted existing user '{existing.username}' (id={existing.id}) to ADMIN.")
            return

        if not args.email or not args.password:
            raise SystemExit(
                "User does not exist yet. Provide --email and --password to create a new ADMIN user."
            )

        admin_user = User(
            username=args.username.strip(),
            email=args.email.strip(),
            password=hash_password(args.password),
            role=Role.ADMIN,
        )
        saved = user_repo.save(admin_user)
        print(f"Created ADMIN user '{saved.username}' (id={saved.id}, email={saved.email}).")
    finally:
        db.close()


if __name__ == "__main__":
    main()

