import pytest
from cryptography.fernet import Fernet

from app.core.config import settings
from app.security.webhook_encryption import (
    encrypt_secret,
    decrypt_secret,
)


def test_encrypt_and_decrypt_secret(monkeypatch):
    test_key = Fernet.generate_key().decode()

    monkeypatch.setattr(
        settings,
        "WEBHOOK_ENCRYPTION_KEY",
        test_key,
    )

    original_secret = "fake_webhook_secret_123"

    encrypted = encrypt_secret(original_secret)
    decrypted = decrypt_secret(encrypted)

    assert encrypted != original_secret
    assert decrypted == original_secret


def test_decryption_fails_with_wrong_key(monkeypatch):
    key_a = Fernet.generate_key().decode()
    key_b = Fernet.generate_key().decode()

    monkeypatch.setattr(
        settings,
        "WEBHOOK_ENCRYPTION_KEY",
        key_a,
    )

    encrypted = encrypt_secret("fake_webhook_secret")

    monkeypatch.setattr(
        settings,
        "WEBHOOK_ENCRYPTION_KEY",
        key_b,
    )

    with pytest.raises(ValueError):
        decrypt_secret(encrypted)


def test_decryption_fails_with_modified_ciphertext(monkeypatch):
    test_key = Fernet.generate_key().decode()

    monkeypatch.setattr(
        settings,
        "WEBHOOK_ENCRYPTION_KEY",
        test_key,
    )

    encrypted = encrypt_secret("fake_webhook_secret")

    modified = encrypted[:-1] + (
        "A" if encrypted[-1] != "A" else "B"
    )

    with pytest.raises(ValueError):
        decrypt_secret(modified)
