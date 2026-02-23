import os
import base64
import hashlib
from cryptography.fernet import Fernet, InvalidToken

def _derive_fernet_key(secret: str) -> bytes:
    # Deriva 32 bytes e converte para base64 urlsafe (formato exigido pelo Fernet)
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)

def _fernet() -> Fernet:
    secret = os.getenv("APP_SECRET_KEY")
    if not secret or len(secret.strip()) < 8:
        raise RuntimeError("APP_SECRET_KEY missing/too short. Set it in .env")
    return Fernet(_derive_fernet_key(secret.strip()))

def encrypt(plain: str) -> str:
    return _fernet().encrypt(plain.encode("utf-8")).decode("utf-8")

def decrypt(cipher: str) -> str:
    try:
        return _fernet().decrypt(cipher.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        raise RuntimeError("Failed to decrypt token. APP_SECRET_KEY changed?")