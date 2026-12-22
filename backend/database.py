import os
from urllib.parse import quote_plus
import pymysql
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "portopulse")


def _build_mysql_url() -> str:
    pwd = quote_plus(MYSQL_PASSWORD) if MYSQL_PASSWORD else ""
    auth = f"{MYSQL_USER}:{pwd}" if pwd else f"{MYSQL_USER}:"
    return f"mysql+pymysql://{auth}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"


DATABASE_URL = os.getenv("DATABASE_URL") or _build_mysql_url()


def ensure_mysql_database():
    """Create the MySQL database automatically if it does not exist yet (skips gracefully if user lacks global CREATE privilege)."""
    if not DATABASE_URL.startswith("mysql"):
        return
    try:
        conn = pymysql.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            charset="utf8mb4",
            autocommit=True,
        )
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
        finally:
            conn.close()
    except Exception:
        # In shared/CloudPanel hosting, the database already exists and the DB user only has rights on that DB
        pass


ensure_mysql_database()

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
