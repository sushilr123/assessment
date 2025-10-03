"""
Unit tests for database operations
"""
import pytest
from sqlalchemy.orm import Session
from backend.app.database import TrajectoryMeta, Waypoint, Obstacle
from backend.app.db_helpers import (
    create_trajectory_with_waypoints, get_trajectory_by_id,
    list_trajectories, delete_trajectory, get_database_stats
)
from backend.app.models import PlanRequest, TrajectoryQuery, WallInput, ObstacleInput

class TestDatabaseOperations:
    
    def test_create_trajectory_with_waypoints(self, test_db, sample_plan_data):
        """Test creating a trajectory with waypoints"""
        # Create plan request object
        plan_request = PlanRequest(**sample_plan_data)
        
        # Sample waypoints
        waypoints = [
            {'x': 0.0, 'y': 0.0, 'theta': 0.0, 't': 0.0},
            {'x': 0.25, 'y': 0.0, 'theta': 0.0, 't': 1.0},
            {'x': 0.5, 'y': 0.0, 'theta': 0.0, 't': 2.0}
        ]
        
        # Sample obstacles
        obstacles = [
            {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': 'test_obstacle'}
        ]
        
        # Create trajectory
        trajectory = create_trajectory_with_waypoints(
            db=test_db,
            plan_request=plan_request,
            waypoints=waypoints,
            obstacles=obstacles
        )
        
        assert trajectory.id is not None
        assert trajectory.name == "test_plan"
        assert trajectory.wall_width == 5.0
        assert trajectory.wall_height == 5.0
        assert trajectory.resolution == 0.25
        assert trajectory.planner == "lawnmower"
        assert trajectory.waypoint_count == 3
        assert trajectory.notes == "Test plan for unit testing"
        
        # Check waypoints were created
        waypoints_db = test_db.query(Waypoint).filter(
            Waypoint.trajectory_id == trajectory.id
        ).all()
        assert len(waypoints_db) == 3
        
        # Check obstacles were created
        obstacles_db = test_db.query(Obstacle).filter(
            Obstacle.trajectory_id == trajectory.id
        ).all()
        assert len(obstacles_db) == 1
        assert obstacles_db[0].label == "test_obstacle"
    
    def test_get_trajectory_by_id(self, test_db, sample_plan_data):
        """Test retrieving trajectory by ID"""
        plan_request = PlanRequest(**sample_plan_data)
        waypoints = [{'x': 0.0, 'y': 0.0, 'theta': 0.0, 't': 0.0}]
        
        # Create trajectory
        trajectory = create_trajectory_with_waypoints(
            db=test_db,
            plan_request=plan_request,
            waypoints=waypoints,
            obstacles=[]
        )
        
        # Retrieve by ID
        retrieved = get_trajectory_by_id(test_db, trajectory.id)
        
        assert retrieved is not None
        assert retrieved.id == trajectory.id
        assert retrieved.name == trajectory.name
        
        # Test non-existent ID
        non_existent = get_trajectory_by_id(test_db, 99999)
        assert non_existent is None
    
    def test_list_trajectories_basic(self, test_db, sample_plan_data):
        """Test basic trajectory listing"""
        # Create multiple trajectories
        for i in range(3):
            plan_data = sample_plan_data.copy()
            plan_data['name'] = f"test_plan_{i}"
            plan_request = PlanRequest(**plan_data)
            waypoints = [{'x': float(i), 'y': 0.0, 'theta': 0.0, 't': 0.0}]
            
            create_trajectory_with_waypoints(
                db=test_db,
                plan_request=plan_request,
                waypoints=waypoints,
                obstacles=[]
            )
        
        # List all trajectories
        query_params = TrajectoryQuery(page=1, limit=10)
        trajectories, total = list_trajectories(test_db, query_params)
        
        assert total == 3
        assert len(trajectories) == 3
    
    def test_list_trajectories_pagination(self, test_db, sample_plan_data):
        """Test trajectory listing with pagination"""
        # Create 5 trajectories
        for i in range(5):
            plan_data = sample_plan_data.copy()
            plan_data['name'] = f"test_plan_{i}"
            plan_request = PlanRequest(**plan_data)
            waypoints = [{'x': float(i), 'y': 0.0, 'theta': 0.0, 't': 0.0}]
            
            create_trajectory_with_waypoints(
                db=test_db,
                plan_request=plan_request,
                waypoints=waypoints,
                obstacles=[]
            )
        
        # Test pagination
        query_params = TrajectoryQuery(page=1, limit=2)
        trajectories, total = list_trajectories(test_db, query_params)
        
        assert total == 5
        assert len(trajectories) == 2
        
        # Test second page
        query_params = TrajectoryQuery(page=2, limit=2)
        trajectories, total = list_trajectories(test_db, query_params)
        
        assert total == 5
        assert len(trajectories) == 2
    
    def test_list_trajectories_filtering(self, test_db, sample_plan_data):
        """Test trajectory listing with filters"""
        # Create trajectories with different planners
        for planner in ['lawnmower', 'lawnmower']:
            plan_data = sample_plan_data.copy()
            plan_data['planner'] = planner
            plan_data['name'] = f"test_plan_{planner}"
            plan_request = PlanRequest(**plan_data)
            waypoints = [{'x': 0.0, 'y': 0.0, 'theta': 0.0, 't': 0.0}] * (5 if planner == 'lawnmower' else 3)
            
            create_trajectory_with_waypoints(
                db=test_db,
                plan_request=plan_request,
                waypoints=waypoints,
                obstacles=[]
            )
        
        # Filter by planner
        query_params = TrajectoryQuery(page=1, limit=10, planner='lawnmower')
        trajectories, total = list_trajectories(test_db, query_params)
        
        assert total == 2
        for traj in trajectories:
            assert traj.planner == 'lawnmower'
        
        # Filter by minimum waypoint count
        query_params = TrajectoryQuery(page=1, limit=10, min_waypoint_count=4)
        trajectories, total = list_trajectories(test_db, query_params)
        
        assert total == 2  # Both lawnmower plans have 5 waypoints
    
    def test_delete_trajectory(self, test_db, sample_plan_data):
        """Test trajectory deletion"""
        plan_request = PlanRequest(**sample_plan_data)
        waypoints = [
            {'x': 0.0, 'y': 0.0, 'theta': 0.0, 't': 0.0},
            {'x': 0.25, 'y': 0.0, 'theta': 0.0, 't': 1.0}
        ]
        obstacles = [
            {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': 'test_obstacle'}
        ]
        
        # Create trajectory
        trajectory = create_trajectory_with_waypoints(
            db=test_db,
            plan_request=plan_request,
            waypoints=waypoints,
            obstacles=obstacles
        )
        
        trajectory_id = trajectory.id
        
        # Verify it exists
        assert get_trajectory_by_id(test_db, trajectory_id) is not None
        
        # Verify waypoints exist
        waypoints_count = test_db.query(Waypoint).filter(
            Waypoint.trajectory_id == trajectory_id
        ).count()
        assert waypoints_count == 2
        
        # Verify obstacles exist
        obstacles_count = test_db.query(Obstacle).filter(
            Obstacle.trajectory_id == trajectory_id
        ).count()
        assert obstacles_count == 1
        
        # Delete trajectory
        success = delete_trajectory(test_db, trajectory_id)
        assert success
        
        # Verify trajectory is deleted
        assert get_trajectory_by_id(test_db, trajectory_id) is None
        
        # Verify waypoints are deleted (cascade)
        waypoints_count = test_db.query(Waypoint).filter(
            Waypoint.trajectory_id == trajectory_id
        ).count()
        assert waypoints_count == 0
        
        # Verify obstacles are deleted (cascade)
        obstacles_count = test_db.query(Obstacle).filter(
            Obstacle.trajectory_id == trajectory_id
        ).count()
        assert obstacles_count == 0
        
        # Test deleting non-existent trajectory
        success = delete_trajectory(test_db, 99999)
        assert not success
    
    def test_database_stats(self, test_db, sample_plan_data):
        """Test database statistics function"""
        # Initially empty
        stats = get_database_stats(test_db)
        assert stats['trajectory_count'] == 0
        assert stats['waypoint_count'] == 0
        assert stats['obstacle_count'] == 0
        assert stats['avg_waypoints_per_trajectory'] == 0
        
        # Create some trajectories
        for i in range(2):
            plan_data = sample_plan_data.copy()
            plan_data['name'] = f"test_plan_{i}"
            plan_request = PlanRequest(**plan_data)
            
            # Varying waypoint counts
            waypoint_count = (i + 1) * 3
            waypoints = [
                {'x': float(j), 'y': 0.0, 'theta': 0.0, 't': float(j)}
                for j in range(waypoint_count)
            ]
            
            obstacles = [
                {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': f'obstacle_{i}'}
            ]
            
            create_trajectory_with_waypoints(
                db=test_db,
                plan_request=plan_request,
                waypoints=waypoints,
                obstacles=obstacles
            )
        
        # Check updated stats
        stats = get_database_stats(test_db)
        assert stats['trajectory_count'] == 2
        assert stats['waypoint_count'] == 9  # 3 + 6
        assert stats['obstacle_count'] == 2
        assert stats['avg_waypoints_per_trajectory'] == 4.5  # (3 + 6) / 2
    
    def test_trajectory_model_relationships(self, test_db, sample_plan_data):
        """Test SQLAlchemy model relationships"""
        plan_request = PlanRequest(**sample_plan_data)
        waypoints = [
            {'x': 0.0, 'y': 0.0, 'theta': 0.0, 't': 0.0},
            {'x': 1.0, 'y': 1.0, 'theta': 1.57, 't': 1.0}
        ]
        obstacles = [
            {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': 'test_obstacle'}
        ]
        
        # Create trajectory
        trajectory = create_trajectory_with_waypoints(
            db=test_db,
            plan_request=plan_request,
            waypoints=waypoints,
            obstacles=obstacles
        )
        
        # Test relationships by querying the trajectory and accessing related objects
        retrieved_trajectory = test_db.query(TrajectoryMeta).filter(
            TrajectoryMeta.id == trajectory.id
        ).first()
        
        # Load related waypoints
        assert len(retrieved_trajectory.waypoints) == 2
        assert retrieved_trajectory.waypoints[0].trajectory_id == trajectory.id
        
        # Load related obstacles
        assert len(retrieved_trajectory.obstacles) == 1
        assert retrieved_trajectory.obstacles[0].trajectory_id == trajectory.id
        assert retrieved_trajectory.obstacles[0].label == 'test_obstacle'