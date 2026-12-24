import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _fernet(key_value: str) -> Fernet:
    key = base64.urlsafe_b64encode(
        hashlib.sha256(key_value.encode("utf-8")).digest()
    )
    return Fernet(key)


def encrypt_credential(credential: str) -> str:
    return _fernet(settings.credential_encryption_key).encrypt(
        credential.encode("utf-8")
    ).decode("ascii")


def decrypt_credential(ciphertext: str) -> str:
    keys = [settings.credential_encryption_key, *settings.credential_encryption_previous_keys]
    for key in keys:
        try:
            return _fernet(key).decrypt(ciphertext.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeDecodeError):
            continue
    raise ValueError("Encrypted credential cannot be decrypted with configured keys")


def credential_hint(credential: str) -> str:
    return f"****{credential[-4:]}" if credential else ""
