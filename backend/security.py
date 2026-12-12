
import os
from pathlib import Path

from dotenv import load_dotenv
from cryptography.fernet import Fernet, InvalidToken

from cryptography.hazmat.primitives.asymmetric import (
    rsa,
    padding
)
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# RSA key storage paths
KEY_DIR = BASE_DIR / "secrets"
PRIVATE_KEY_PATH = KEY_DIR / "private_key.pem"
PUBLIC_KEY_PATH = KEY_DIR / "public_key.pem"


# --------------------------------------------------
# 1. FERNET ENCRYPTION AND DECRYPTION
# --------------------------------------------------

def get_fernet():
    key = os.getenv("FERNET_KEY")

    if not key:
        raise RuntimeError("FERNET_KEY is missing from .env")

    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as error:
        raise RuntimeError("Invalid FERNET_KEY in .env") from error


def encrypt_data(data):
    if not isinstance(data, str):
        raise TypeError("Data must be a string")

    encrypted = get_fernet().encrypt(data.encode("utf-8"))
    return encrypted.decode("utf-8")


def decrypt_data(encrypted_data):
    if not isinstance(encrypted_data, str):
        raise TypeError("Encrypted data must be a string")

    try:
        decrypted = get_fernet().decrypt(
            encrypted_data.encode("utf-8")
        )
        return decrypted.decode("utf-8")
    except (InvalidToken, UnicodeDecodeError) as error:
        raise ValueError("Unable to decrypt data") from error


# --------------------------------------------------
# 2. RSA KEY GENERATION
# --------------------------------------------------

def generate_rsa_keys():
    KEY_DIR.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    public_key = private_key.public_key()

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    PRIVATE_KEY_PATH.write_bytes(private_pem)
    PUBLIC_KEY_PATH.write_bytes(public_pem)

    # Restrict private-key permissions where supported
    try:
        os.chmod(PRIVATE_KEY_PATH, 0o600)
    except OSError:
        pass

    return "RSA keys generated successfully!"


# --------------------------------------------------
# 3. LOAD RSA KEYS
# --------------------------------------------------

def ensure_rsa_keys():
    KEY_DIR.mkdir(parents=True, exist_ok=True)

    # Generate a new pair if either key is missing.
    if not PRIVATE_KEY_PATH.exists() or not PUBLIC_KEY_PATH.exists():
        generate_rsa_keys()


def load_private_key():
    ensure_rsa_keys()

    return serialization.load_pem_private_key(
        PRIVATE_KEY_PATH.read_bytes(),
        password=None
    )


def load_public_key():
    ensure_rsa_keys()

    return serialization.load_pem_public_key(
        PUBLIC_KEY_PATH.read_bytes()
    )


# --------------------------------------------------
# 4. RSA DIGITAL SIGNATURE
# --------------------------------------------------

def sign_data(data):
    if not isinstance(data, str):
        raise TypeError("Data to sign must be a string")

    private_key = load_private_key()

    signature = private_key.sign(
        data.encode("utf-8"),
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )

    return signature.hex()


# --------------------------------------------------
# 5. RSA SIGNATURE VERIFICATION
# --------------------------------------------------

def verify_signature(data, signature_hex):
    if not isinstance(data, str) or not isinstance(signature_hex, str):
        return False

    try:
        signature = bytes.fromhex(signature_hex)
        public_key = load_public_key()

        public_key.verify(
            signature,
            data.encode("utf-8"),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )

        return True

    except (InvalidSignature, ValueError, TypeError, OSError):
        return False
