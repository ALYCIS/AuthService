import os

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization

CONNECTION_STRING = os.getenv("DATABASE_URL", "sqlite:///./authentication_db_23_03_2025.db")
DEBUG = True if os.path.exists('.env.example') else False
print("DEBUG: ", DEBUG)

USER_TOKEN_PREFIX = "user_token_"
USER_DATA_PREFIX = "user_data_"

GOOGLE_REDIRECT_URLS = [
    "http://localhost:8002/api/v1/auth/google/callback",
    "https://auth.appsolutions224.com/api/v1/auth/google/callback",
    "https://cra.appsolutions224.com",
    "https://cra.appsolutions224.com/planning",
    "http://localhost:8080/test_oauth_client.html",
    "http://127.0.0.1:8080/test_oauth_client.html"
]

WHATSAPP_REDIRECT_URLS = [
    "https://auth.appsolutions224.com/api/v1/auth/whatsapp/callback",
    "https://cra.appsolutions224.com",
    "https://cra.appsolutions224.com/planning"
]

def load_private_key():
    private_key_path = os.environ["PRIVATE_KEY_PATH"]
    with open(private_key_path, "rb") as key_file:
        return serialization.load_pem_private_key(
            key_file.read(),
            password=None,
            backend=default_backend()
        )

def load_public_key():
    public_key_path = os.environ["PUBLIC_KEY_PATH"]
    with open(public_key_path, "rb") as key_file:
        return serialization.load_pem_public_key(
            key_file.read(),
            backend=default_backend()
        )

private_key = load_private_key()
public_key = load_public_key()

# Serialize keys for storage
PRIVATE_KEY = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
).decode('utf-8')

PUBLIC_KEY = public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
).decode('utf-8')
