import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://uply_app:uply_app_password@localhost:5432/uply",
)
JWT_SECRET = os.getenv("JWT_SECRET", "dev_only_change_me_32_chars_minimum_000000")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))
AI_API_KEY = os.getenv("AI_API_KEY", "")
CHECKUP_INTERVAL_MINUTES = int(os.getenv("CHECKUP_INTERVAL_MINUTES", "15"))
