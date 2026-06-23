from typing import Optional
from sqlalchemy.orm import Session
from database.models import User
from database.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_email(self, email: str) -> Optional[User]:
        """Fetch a user by their unique email address (case-insensitive)."""
        return (
            self.db.query(User)
            .filter(func_lower(User.email) == email.strip().lower())
            .first()
        )

    def get_by_username(self, username: str) -> Optional[User]:
        """Fetch a user by their unique username (case-insensitive)."""
        return (
            self.db.query(User)
            .filter(func_lower(User.username) == username.strip().lower())
            .first()
        )

    def create_user(self, email: str, username: str) -> User:
        """Create a new user profile."""
        user = User(
            email=email.strip().lower(),
            username=username.strip().lower(),
        )
        return self.create(user)


def func_lower(column):
    """Helper to perform case-insensitive comparison in SQLAlchemy queries."""
    from sqlalchemy import func
    return func.lower(column)
