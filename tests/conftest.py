"""
Test configuration and fixtures
"""
import pytest
import os
import tempfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.planner import create_planner

# Test database setup
@pytest.fixture(scope="function")
def test_db():
    """Create a temporary test database"""
    from sqlalchemy import event
    
    # Create temporary database
    db_fd, db_path = tempfile.mkstemp()
    database_url = f"sqlite:///{db_path}"
    
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False}
    )
    
    # Enable foreign key constraints for SQLite
    @event.listens_for(engine, "connect")
    def enable_sqlite_fks(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    
    Base.metadata.create_all(bind=engine)
    
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine
    )
    
    def override_get_db():
        try:
            db = TestingSessionLocal()
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    
    yield TestingSessionLocal()
    
    # Cleanup
    try:
        os.close(db_fd)
        os.unlink(db_path)
    except (PermissionError, FileNotFoundError, OSError):
        pass  # Ignore cleanup errors on Windows
    
    app.dependency_overrides.clear()

@pytest.fixture
def client():
    """Create a test client"""
    return TestClient(app)

@pytest.fixture
def sample_plan_data():
    """Sample plan data for testing"""
    return {
        "name": "test_plan",
        "wall": {
            "width": 5.0,
            "height": 5.0
        },
        "obstacles": [
            {
                "x": 2.5,
                "y": 2.5,
                "width": 0.5,
                "height": 0.5,
                "label": "test_obstacle"
            }
        ],
        "planner": "lawnmower",
        "resolution": 0.25,
        "notes": "Test plan for unit testing"
    }

@pytest.fixture
def sample_obstacles():
    """Sample obstacles for planner testing"""
    return [
        {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': 'obstacle1'}
    ]