import os
import base64

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def get_encryption_key():
    """Retrieve the AES-256 key from local configuration or Azure."""

    import database

    database._read_env_file()

    encoded_key = os.environ.get("JOURNAL_ENCRYPTION_KEY")

    if not encoded_key:
        if os.environ.get("AZURE_KEY_VAULT_URL"):
            secret_name = os.environ.get(
                "JOURNAL_ENCRYPTION_KEY_SECRET_NAME",
                "moodpulse-journal-encryption-key"
            )

            encoded_key = database.key_vault_secret(secret_name)

        else:
            raise RuntimeError("Journal encryption key is missing.")

    key = base64.b64decode(encoded_key, validate=True)

    if len(key) != 32:
        raise ValueError("Encryption key must be 32 bytes.")

    return key


def encrypt_journal(content, user_id):
    """Encrypt journal content using AES-256-GCM."""

    key = get_encryption_key()
    aesgcm = AESGCM(key)

    nonce = os.urandom(12)
    associated_data = f"moodpulse:journal:{user_id}".encode("utf-8")

    ciphertext = aesgcm.encrypt(
        nonce,
        content.encode("utf-8"),
        associated_data
    )

    encrypted_data = nonce + ciphertext

    return base64.b64encode(encrypted_data).decode("utf-8")


def decrypt_journal(encrypted_content, user_id):
    """Decrypt journal content using AES-256-GCM."""

    key = get_encryption_key()
    aesgcm = AESGCM(key)

    encrypted_data = base64.b64decode(
        encrypted_content,
        validate=True
    )

    nonce = encrypted_data[:12]
    ciphertext = encrypted_data[12:]

    associated_data = f"moodpulse:journal:{user_id}".encode("utf-8")

    plaintext = aesgcm.decrypt(
        nonce,
        ciphertext,
        associated_data
    )

    return plaintext.decode("utf-8")