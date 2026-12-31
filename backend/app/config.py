import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent / ".env")


def _can_connect_mysql(uri: str) -> bool:
    """Verify MySQL reachability before committing to the MySQL URI."""
    try:
        engine = create_engine(uri, connect_args={"connect_timeout": 2})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


def resolve_database_uri() -> tuple[str, str]:
    """Return (sqlalchemy_uri, engine_mode) preferring MySQL with optional SQLite fallback."""
    explicit_uri = os.getenv("DATABASE_URL")
    if explicit_uri:
        if explicit_uri.startswith("postgres://"):
            explicit_uri = explicit_uri.replace("postgres://", "postgresql://", 1)
        mode = "sqlite" if explicit_uri.startswith("sqlite") else ("postgres" if explicit_uri.startswith("postgresql") else "mysql")
        return explicit_uri, mode

    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    user = os.getenv("DB_USER", "medibot")
    password = os.getenv("DB_PASSWORD", "medibot_pass")
    db_name = os.getenv("DB_NAME", "medibot_db")
    mysql_uri = f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}?charset=utf8mb4&ssl_verify_cert=false&ssl_verify_identity=false"

    if _can_connect_mysql(mysql_uri):
        return mysql_uri, "mysql"

    fallback = os.getenv("DB_FALLBACK_SQLITE", "true").lower() in ("1", "true", "yes")
    if fallback:
        instance_dir = BASE_DIR / "instance"
        instance_dir.mkdir(parents=True, exist_ok=True)
        sqlite_path = (instance_dir / "medibot.db").as_posix()
        return f"sqlite:///{sqlite_path}", "sqlite-fallback"

    return mysql_uri, "mysql"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "medibot-dev-secret-key")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI, DB_ENGINE_MODE = resolve_database_uri()
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
