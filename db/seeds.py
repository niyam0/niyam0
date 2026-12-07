"""Database seeding (idempotent). Run: python manage.py db seed"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run_seeds() -> None:
    from app.helpers.password_helper import hash_password
    from app.models.user import User
    from config.database import SessionLocal

    db = SessionLocal()
    try:
        if not User.find_by(db, email="admin@example.com"):
            User.create(db, email="admin@example.com", name="Admin", role="admin",
                        password_digest=hash_password(os.environ.get("SEED_ADMIN_PASSWORD", "changeme123")))
            print("Seeded admin@example.com")
        else:
            print("Seeds: admin already present")
    finally:
        db.close()
