"""
Database models and schema for coverage planning
"""
from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, ForeignKey, Text, text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
import os

Base = declarative_base()

class TrajectoryMeta(Base):
    """Trajectory metadata table"""
    __tablename__ = "trajectory_meta"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    wall_width = Column(Float, nullable=False)
    wall_height = Column(Float, nullable=False)
    resolution = Column(Float, nullable=False)
    planner = Column(String(100), nullable=False)
    waypoint_count = Column(Integer, default=0)
    notes = Column(Text)
    
    # Relationships
    waypoints = relationship("Waypoint", back_populates="trajectory", cascade="all, delete-orphan")
    obstacles = relationship("Obstacle", back_populates="trajectory", cascade="all, delete-orphan")

class Waypoint(Base):
    """Waypoints table for trajectory positions"""
    __tablename__ = "waypoint"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trajectory_id = Column(Integer, ForeignKey("trajectory_meta.id"), nullable=False)
    seq = Column(Integer, nullable=False)  # ordering index
    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    theta = Column(Float, default=0.0)  # heading in radians
    t = Column(Float, default=0.0)      # timestamp relative to start
    
    # Relationship
    trajectory = relationship("TrajectoryMeta", back_populates="waypoints")

class Obstacle(Base):
    """Obstacles table for rectangular obstacles"""
    __tablename__ = "obstacle"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trajectory_id = Column(Integer, ForeignKey("trajectory_meta.id"), nullable=False)
    x = Column(Float, nullable=False)      # center x
    y = Column(Float, nullable=False)      # center y
    width = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    label = Column(String(255))
    
    # Relationship
    trajectory = relationship("TrajectoryMeta", back_populates="obstacles")

# Database configuration
def get_database_url():
    """Get database URL (SQLite for this project)"""
    db_path = os.path.join(os.path.dirname(__file__), "coverage_planning.db")
    return f"sqlite:///{db_path}"

def create_engine_instance():
    """Create database engine"""
    database_url = get_database_url()
    engine = create_engine(
        database_url,
        echo=False,  # Set to True for SQL query logging
        connect_args={"check_same_thread": False}  # SQLite specific
    )
    return engine

def create_tables(engine):
    """Create all tables"""
    Base.metadata.create_all(bind=engine)

def get_sessionmaker(engine):
    """Get session maker"""
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Global engine and session factory
engine = create_engine_instance()
SessionLocal = get_sessionmaker(engine)

def get_db():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Initialize database
def init_database():
    """Initialize database with tables"""
    create_tables(engine)
    
    # Try to enable R-Tree extension for spatial indexing
    try:
        with engine.connect() as conn:
            # Check if R-Tree extension is available
            result = conn.execute(text("PRAGMA compile_options;")).fetchall()
            rtree_available = any("RTREE" in str(option) for option in result)
            
            if rtree_available:
                # Create R-Tree virtual table for spatial indexing
                conn.execute(text("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS waypoint_rtree USING rtree(
                        id,
                        min_x, max_x,
                        min_y, max_y
                    );
                """))
                print("R-Tree extension enabled for spatial indexing")
            else:
                print("R-Tree extension not available, using regular indexes")
                # Create regular indexes as fallback
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_waypoint_x ON waypoint(x);"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_waypoint_y ON waypoint(y);"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS idx_waypoint_trajectory_id ON waypoint(trajectory_id);"))
            
            conn.commit()
    except Exception as e:
        print(f"Error setting up spatial indexing: {e}")
        # Create basic indexes as fallback
        with engine.connect() as conn:
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_waypoint_x ON waypoint(x);"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_waypoint_y ON waypoint(y);"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_waypoint_trajectory_id ON waypoint(trajectory_id);"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_trajectory_created_at ON trajectory_meta(created_at);"))
            conn.commit()

if __name__ == "__main__":
    init_database()
    print("Database initialized successfully")