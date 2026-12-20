from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def encrypt_secret(plain_secret: str) -> str:
    encryption_key = settings.WEBHOOK_ENCRYPTION_KEY.encode("utf-8")

    fernet = Fernet(encryption_key)

    encrypted_secret = fernet.encrypt(
        plain_secret.encode("utf-8")
    )

    return encrypted_secret.decode("utf-8")


def decrypt_secret(encrypted_secret: str) -> str:
    encryption_key = settings.WEBHOOK_ENCRYPTION_KEY.encode("utf-8")

    fernet = Fernet(encryption_key)

    try:
        decrypted_secret = fernet.decrypt(
            encrypted_secret.encode("utf-8")
        )
    except InvalidToken:
        raise ValueError("Unable to decrypt webhook secret") from None

    return decrypted_secret.decode("utf-8")
