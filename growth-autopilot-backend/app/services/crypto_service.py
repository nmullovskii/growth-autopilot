import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from ..config import settings


class CredentialCryptoService:
    def __init__(self, secret: str | None = None):
        key_material = hashlib.sha256((secret or settings.secret_key).encode()).digest()
        self._fernet = Fernet(base64.urlsafe_b64encode(key_material))

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode()).decode()

    def decrypt(self, value: str) -> str | None:
        try:
            return self._fernet.decrypt(value.encode()).decode()
        except InvalidToken:
            return None
