"""
Fernet symmetric encryption -- per-tenant keys derived from master key.
Used to encrypt sensitive medical fields at the application layer.
"""
import base64
import hashlib
import logging
from typing import Optional

from cryptography.fernet import Fernet

from app.config import get_settings

logger = logging.getLogger("careiq.encryption")


def _derive_tenant_key(tenant_id: str) -> bytes:
    """Derive a Fernet key for a specific tenant using HKDF-like derivation."""
    settings = get_settings()
    master = settings.master_encryption_key.encode()
    salt = f"careiq-tenant-{tenant_id}".encode()
    derived = hashlib.pbkdf2_hmac("sha256", master, salt, iterations=100_000)
    return base64.urlsafe_b64encode(derived)


def get_fernet(tenant_id: str) -> Fernet:
    """Get a Fernet cipher instance for the given tenant."""
    key = _derive_tenant_key(tenant_id)
    return Fernet(key)


def encrypt_field(value: str, tenant_id: str) -> bytes:
    """Encrypt a string field using the tenant's Fernet key."""
    if not value:
        return b""
    fernet = get_fernet(tenant_id)
    return fernet.encrypt(value.encode())


def decrypt_field(encrypted: bytes, tenant_id: str) -> str:
    """Decrypt an encrypted field using the tenant's Fernet key."""
    if not encrypted:
        return ""
    fernet = get_fernet(tenant_id)
    return fernet.decrypt(encrypted).decode()


def encrypt_json(data: dict | list, tenant_id: str) -> bytes:
    """Encrypt a JSON-serializable object."""
    import json
    return encrypt_field(json.dumps(data), tenant_id)


def decrypt_json(encrypted: bytes, tenant_id: str) -> dict | list:
    """Decrypt an encrypted JSON object."""
    import json
    decrypted = decrypt_field(encrypted, tenant_id)
    if not decrypted:
        return {}
    return json.loads(decrypted)
