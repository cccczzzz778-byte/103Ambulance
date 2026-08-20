import os


class Settings:
    APP_NAME = os.getenv("APP_NAME", "103 Emergency Control")
    APP_ENV = os.getenv("APP_ENV", "development")
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./emergency103.db")
    SECRET_KEY = os.getenv("SECRET_KEY", "CHANGE-ME-IN-PRODUCTION-103-SECRET")
    ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "480"))
    CORS_ORIGINS = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080").split(",") if x.strip()]
    SEED_DEMO = os.getenv("SEED_DEMO", "true").lower() == "true"


settings = Settings()
