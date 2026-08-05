"""Password hashing tests."""

from app.services.password_service import PasswordService


def test_password_hashing_and_verification() -> None:
    """Bcrypt hashes are salted and verify only the original password."""
    service = PasswordService()
    password = "StrongPassword!42"

    first_hash = service.hash(password)
    second_hash = service.hash(password)

    assert first_hash != password
    assert first_hash != second_hash
    assert service.verify(password, first_hash)
    assert not service.verify("WrongPassword!42", first_hash)
