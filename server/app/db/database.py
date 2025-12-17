from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# Absolute path to jobs.db
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))  # server/app/db -> server
DB_PATH = os.path.join(BASE_DIR, "jobs.db")
DB_PATH = os.path.abspath(DB_PATH)

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()