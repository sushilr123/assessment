#!/usr/bin/env python3
"""
Debug script to test the API endpoint that's causing 500 errors
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

import traceback
from backend.app.database import Base, engine, get_sessionmaker
from backend.app.db_helpers import get_trajectory_with_details, create_trajectory_with_waypoints
from backend.app.models import PlanRequest

def test_get_trajectory_with_details():
    """Test the function that's likely causing the 500 error"""
    
    # Create a session
    SessionLocal = get_sessionmaker(engine)
    db = SessionLocal()
    
    try:
        # First, let's see if there are any existing trajectories
        from backend.app.database import TrajectoryMeta
        existing_trajectories = db.query(TrajectoryMeta).all()
        print(f"Existing trajectories: {len(existing_trajectories)}")
        
        if existing_trajectories:
            # Test with an existing trajectory
            traj_id = existing_trajectories[0].id
            print(f"Testing with trajectory ID: {traj_id}")
            
            # This is the call that might be failing
            result = get_trajectory_with_details(
                db=db,
                trajectory_id=traj_id,
                waypoint_limit=100,
                waypoint_offset=0
            )
            
            if result:
                print(f"Success! Got trajectory: {result.name}")
                print(f"Waypoints: {len(getattr(result, 'waypoints', []))}")
                print(f"Obstacles: {len(getattr(result, 'obstacles', []))}")
            else:
                print("No result returned")
        else:
            print("No existing trajectories to test with")
            
    except Exception as e:
        print(f"Error: {e}")
        print("Traceback:")
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_get_trajectory_with_details()