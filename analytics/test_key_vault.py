import base64

from unittest.mock import patch
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import database
from encryption import get_encryption_key


def test_azure_journal_key_retrieval(monkeypatch):
    test_key = AESGCM.generate_key(bit_length=256)
    encoded_key = base64.b64encode(test_key).decode()

    monkeypatch.setattr(database, "_read_env_file", lambda: None)
    monkeypatch.delenv("JOURNAL_ENCRYPTION_KEY", raising=False)

    monkeypatch.setenv(
        "AZURE_KEY_VAULT_URL",
        "https://test-vault.vault.azure.net/"
    )

    monkeypatch.setenv(
        "JOURNAL_ENCRYPTION_KEY_SECRET_NAME",
        "moodpulse-journal-encryption-key"
    )

    with patch(
        "database.key_vault_secret",
        return_value=encoded_key
    ) as vault:

        assert get_encryption_key() == test_key

        vault.assert_called_once_with(
            "moodpulse-journal-encryption-key"
        )


def test_separate_azure_secrets(monkeypatch):
    monkeypatch.setattr(database, "_read_env_file", lambda: None)
    monkeypatch.setattr(database, "_key_vault_cache", {})

    monkeypatch.setenv("FLASK_SECRET_KEY", "temporary-session-key")

    monkeypatch.setenv(
        "AZURE_KEY_VAULT_URL",
        "https://test-vault.vault.azure.net/"
    )

    with patch("azure.identity.DefaultAzureCredential"):
        with patch("azure.keyvault.secrets.SecretClient") as client:

            client.return_value.get_secret.return_value.value = (
                "temporary-journal-key"
            )

            assert database.key_vault_secret() == "temporary-session-key"

            assert database.key_vault_secret(
                "moodpulse-journal-encryption-key"
            ) == "temporary-journal-key"

            client.return_value.get_secret.assert_called_once_with(
                "moodpulse-journal-encryption-key"
            )