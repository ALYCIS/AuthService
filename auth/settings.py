import os

CONNECTION_STRING = os.getenv("DATABASE_URL", "sqlite:///./authentication_db_23_03_2025.db")
DEBUG = True #if os.path.exists('.env.example') else False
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
