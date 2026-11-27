import os
import urllib.parse
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

logger = logging.getLogger("smartdine.database")

def sanitize_database_url(url: str) -> str:
    """
    Safely escapes special characters in database passwords (e.g. '@' in 'Sahu@8128')
    preventing SQLAlchemy parsing ambiguity.
    """
    if "://" in url and not url.startswith("sqlite"):
        prefix, rest = url.split("://", 1)
        if "@" in rest:
            user_pass, host_db = rest.rsplit("@", 1)
            if ":" in user_pass:
                user, password = user_pass.split(":", 1)
                encoded_password = urllib.parse.quote_plus(urllib.parse.unquote_plus(password))
                return f"{prefix}://{user}:{encoded_password}@{host_db}"
    return url

def get_engine(database_url: str):
    database_url = sanitize_database_url(database_url)
    if database_url.startswith("sqlite"):
        raw_path = database_url.replace("sqlite:///", "")
        if not os.path.isabs(raw_path):
            backend_db = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "smartdine.db"))
            root_db = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "smartdine.db"))
            target_path = backend_db if os.path.exists(backend_db) else root_db
            database_url = f"sqlite:///{target_path.replace(os.sep, '/')}"
        return create_engine(
            database_url,
            connect_args={"check_same_thread": False}
        )
    else:
        try:
            connect_args = {}
            if "mysql" in database_url:
                connect_args = {"connect_timeout": 3}
            eng = create_engine(
                database_url,
                pool_pre_ping=True,
                pool_recycle=3600,
                connect_args=connect_args
            )
            # Test connection
            with eng.connect() as conn:
                pass
            return eng
        except Exception as e:
            logger.warning(
                f"Failed to connect to MySQL database at '{database_url}': {e}. "
                f"Falling back to SQLite database for continuous operation."
            )
            backend_db = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "smartdine.db"))
            return create_engine(
                f"sqlite:///{backend_db.replace(os.sep, '/')}",
                connect_args={"check_same_thread": False}
            )

engine = get_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
