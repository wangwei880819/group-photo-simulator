"""API 依赖注入"""
from sqlalchemy.orm import Session
from app.models.database import SessionLocal


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
