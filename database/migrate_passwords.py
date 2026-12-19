from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.security import hash_password
from database.models import User
from database.session import engine


def migrate_passwords() -> int:
    # Старый API принимал до 24 символов. Строки с хешами Argon2id длиннее.
    legacy_users = (
        select(User)
        .where(func.length(User.password_hash) <= 24)
        .with_for_update()
    )
    migrated = 0

    with Session(engine) as session, session.begin():
        for user in session.scalars(legacy_users):
            user.password_hash = hash_password(user.password_hash)
            migrated += 1

    return migrated


if __name__ == "__main__":
    print(f"Паролей переведено на Argon2id: {migrate_passwords()}")
