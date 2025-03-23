import os

CONNECTION_STRING = os.getenv("DATABASE_URL", "sqlite:///./authentication_db_23_03_2025.db")
DEBUG = True if os.path.exists('.env.example') else False
print("DEBUG: ", DEBUG)

USER_TOKEN_PREFIX = "user_token_"
USER_DATA_PREFIX = "user_data_"