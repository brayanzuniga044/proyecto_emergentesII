import os
from dotenv import load_dotenv

load_dotenv()

IS_PRODUCTION = os.getenv("APP_ENV", "development").lower() == "production" or bool(os.getenv("RENDER"))

def _database_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        if IS_PRODUCTION:
            raise RuntimeError("DATABASE_URL debe apuntar a una base PostgreSQL en producción.")
        return "sqlite:///sigfar-dev.sqlite"

    # Render may provide postgres://; SQLAlchemy 2 uses the psycopg dialect.
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    if IS_PRODUCTION and not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("DATABASE_URL de producción debe usar PostgreSQL con psycopg.")
    return url


SECRET_KEY = os.getenv("SECRET_KEY")
if IS_PRODUCTION and not SECRET_KEY:
    raise RuntimeError("SECRET_KEY debe estar configurada en producción.")


class Config:
    SECRET_KEY = SECRET_KEY or "clave-local-solo-para-desarrollo"
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_TIME_LIMIT = 3600
    REMEMBER_COOKIE_HTTPONLY = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_PRODUCTION
    REMEMBER_COOKIE_SECURE = IS_PRODUCTION
