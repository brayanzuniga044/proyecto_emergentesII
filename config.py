import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()


def _database_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        return "mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4".format(
            user=quote_plus(os.getenv("DB_USER", "root")),
            password=quote_plus(os.getenv("DB_PASSWORD", "")),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "3306"),
            database=os.getenv("DB_NAME", "farmacorp_db"),
        )

    # Render supplies PostgreSQL URLs using postgres://; SQLAlchemy 2 expects
    # the explicit postgresql:// scheme.
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


IS_PRODUCTION = os.getenv("APP_ENV", "development").lower() == "production" or bool(os.getenv("RENDER"))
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
