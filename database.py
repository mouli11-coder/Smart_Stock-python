import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Set DATABASE_URL to a PostgreSQL connection string for cloud deployment.
# The local SQLite fallback is only for learning/testing the API on your PC.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./smartstock_cloud_demo.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
