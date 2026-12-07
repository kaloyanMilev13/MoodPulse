import base64
import pytest
import database

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from encryption import encrypt_journal, decrypt_journal


@pytest.fixture(autouse=True)
def setup_test_key(monkeypatch):
    """Generate a temporary encryption key for each test."""

    monkeypatch.setattr(database, "_read_env_file", lambda: None)

    test_key = AESGCM.generate_key(bit_length=256)

    monkeypatch.setenv(
        "JOURNAL_ENCRYPTION_KEY",
        base64.b64encode(test_key).decode()
    )


USER_ID = 7
CONTENT = "Today I felt much better."


def test_encryption_and_decryption():
    encrypted = encrypt_journal(CONTENT, USER_ID)

    assert encrypted != CONTENT
    assert decrypt_journal(encrypted, USER_ID) == CONTENT


def test_unique_encrypted_output():
    first = encrypt_journal(CONTENT, USER_ID)
    second = encrypt_journal(CONTENT, USER_ID)

    assert first != second


def test_incorrect_user_id():
    encrypted = encrypt_journal(CONTENT, USER_ID)

    with pytest.raises(InvalidTag):
        decrypt_journal(encrypted, 8)


def test_modified_encrypted_content():
    encrypted = encrypt_journal(CONTENT, USER_ID)

    modified = bytearray(base64.b64decode(encrypted))
    modified[-1] ^= 1
    modified = base64.b64encode(modified).decode()

    with pytest.raises(InvalidTag):
        decrypt_journal(modified, USER_ID)


def test_incorrect_encryption_key(monkeypatch):
    encrypted = encrypt_journal(CONTENT, USER_ID)

    wrong_key = AESGCM.generate_key(bit_length=256)

    monkeypatch.setenv(
        "JOURNAL_ENCRYPTION_KEY",
        base64.b64encode(wrong_key).decode()
    )

    with pytest.raises(InvalidTag):
        decrypt_journal(encrypted, USER_ID)