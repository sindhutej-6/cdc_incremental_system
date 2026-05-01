import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.database import Base, get_db
from app.models import User, Watermark
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

# Use a file-based SQLite database for testing to avoid connection issues
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    # Create tables
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    # Seed data
    now = datetime.now(timezone.utc)
    user1 = User(name="Alice", email="alice@test.com", created_at=now, updated_at=now)
    user2 = User(name="Bob", email="bob@test.com", created_at=now - timedelta(days=2), updated_at=now - timedelta(days=1))
    user3 = User(name="Charlie", email="charlie@test.com", created_at=now - timedelta(days=1), updated_at=now - timedelta(days=1), is_deleted=True)
    
    db.add_all([user1, user2, user3])
    
    # Add a watermark for test-consumer
    watermark = Watermark(consumer_id="test-consumer", last_exported_at=now - timedelta(days=1))
    db.add(watermark)
    
    db.commit()
    
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
            
    app.dependency_overrides[get_db] = override_get_db
    
    with patch("app.export_service.SessionLocal", return_value=db_session):
        with TestClient(app) as c:
            yield c
    
    app.dependency_overrides.clear()
