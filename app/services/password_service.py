"""Password hashing and verification."""

from passlib.context import CryptContext


class PasswordService:
    """Hash and verify passwords exclusively with bcrypt."""

    _context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def hash(self, password: str) -> str:
        """Return a salted bcrypt hash."""
        return self._context.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        """Safely compare a password with a stored hash."""
        return self._context.verify(password, password_hash)
