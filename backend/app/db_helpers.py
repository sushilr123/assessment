"""
Database helper functions for CRUD operations
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, text
from typing import List, Optional, Tuple
from datetime import datetime

from .database import TrajectoryMeta, Waypoint, Obstacle
from .models import PlanRequest, TrajectoryQuery, BoundingBox

def create_trajectory_with_waypoints(
    db: Session,
    plan_request: PlanRequest,
    waypoints: List[dict],
    obstacles: List[dict] = None
) -> TrajectoryMeta:
    """Create a new trajectory with waypoints and obstacles"""
    
    # Create trajectory metadata
    trajectory = TrajectoryMeta(
        name=plan_request.name,
        wall_width=plan_request.wall.width,
        wall_height=plan_request.wall.height,
        resolution=plan_request.resolution,
        planner=plan_request.planner,
        waypoint_count=len(waypoints),
        notes=plan_request.notes
    )
    
    db.add(trajectory)
    db.flush()  # Get the ID without committing
    
    # Create waypoints
    waypoint_objects = []
    for i, wp in enumerate(waypoints):
        waypoint = Waypoint(
            trajectory_id=trajectory.id,
            seq=i,
            x=wp['x'],
            y=wp['y'],
            theta=wp.get('theta', 0.0),
            t=wp.get('t', i * 1.0)  # Default timing
        )
        waypoint_objects.append(waypoint)
    
    db.add_all(waypoint_objects)
    
    # Create obstacles if provided
    if obstacles:
        obstacle_objects = []
        for obs in obstacles:
            obstacle = Obstacle(
                trajectory_id=trajectory.id,
                x=obs['x'],
                y=obs['y'],
                width=obs['width'],
                height=obs['height'],
                label=obs.get('label', '')
            )
            obstacle_objects.append(obstacle)
        
        db.add_all(obstacle_objects)
    
    db.commit()
    db.refresh(trajectory)
    
    # Update spatial index if R-Tree is available
    try:
        _update_spatial_index(db, trajectory.id, waypoint_objects)
    except Exception as e:
        print(f"Warning: Could not update spatial index: {e}")
    
    return trajectory

def get_trajectory_by_id(db: Session, trajectory_id: int) -> Optional[TrajectoryMeta]:
    """Get trajectory metadata by ID (without waypoints/obstacles)"""
    from sqlalchemy.orm import noload
    
    return db.query(TrajectoryMeta)\
        .options(noload(TrajectoryMeta.waypoints), noload(TrajectoryMeta.obstacles))\
        .filter(TrajectoryMeta.id == trajectory_id)\
        .first()

def get_trajectory_with_details(
    db: Session, 
    trajectory_id: int,
    waypoint_limit: int = 100,
    waypoint_offset: int = 0
) -> Optional[TrajectoryMeta]:
    """Get trajectory with waypoints and obstacles"""
    # Get trajectory without noload to allow setting relationships
    trajectory = db.query(TrajectoryMeta)\
        .filter(TrajectoryMeta.id == trajectory_id)\
        .first()
    
    if not trajectory:
        return None
    
    # Load waypoints with pagination
    waypoints = (db.query(Waypoint)
                .filter(Waypoint.trajectory_id == trajectory_id)
                .order_by(Waypoint.seq)
                .offset(waypoint_offset)
                .limit(waypoint_limit)
                .all())
    
    # Load obstacles
    obstacles = (db.query(Obstacle)
                .filter(Obstacle.trajectory_id == trajectory_id)
                .all())
    
    # Manually set relationships for response
    trajectory.waypoints = waypoints
    trajectory.obstacles = obstacles
    
    return trajectory

def list_trajectories(
    db: Session,
    query_params: TrajectoryQuery
) -> Tuple[List[TrajectoryMeta], int]:
    """List trajectories with filtering and pagination"""
    
    base_query = db.query(TrajectoryMeta)
    
    # Apply filters
    filters = []
    
    if query_params.planner:
        filters.append(TrajectoryMeta.planner == query_params.planner)
    
    if query_params.min_waypoint_count is not None:
        filters.append(TrajectoryMeta.waypoint_count >= query_params.min_waypoint_count)
    
    if query_params.created_after:
        filters.append(TrajectoryMeta.created_at >= query_params.created_after)
    
    if query_params.created_before:
        filters.append(TrajectoryMeta.created_at <= query_params.created_before)
    
    # Bounding box filter (check if trajectory has waypoints in the bbox)
    if query_params.bbox:
        bbox_subquery = (db.query(Waypoint.trajectory_id)
                        .filter(
                            and_(
                                Waypoint.x >= query_params.bbox.min_x,
                                Waypoint.x <= query_params.bbox.max_x,
                                Waypoint.y >= query_params.bbox.min_y,
                                Waypoint.y <= query_params.bbox.max_y
                            )
                        ).distinct())
        filters.append(TrajectoryMeta.id.in_(bbox_subquery))
    
    if filters:
        base_query = base_query.filter(and_(*filters))
    
    # Get total count
    total = base_query.count()
    
    # Apply pagination
    trajectories = (base_query
                   .order_by(TrajectoryMeta.created_at.desc())
                   .offset((query_params.page - 1) * query_params.limit)
                   .limit(query_params.limit)
                   .all())
    
    return trajectories, total

def delete_trajectory(db: Session, trajectory_id: int) -> bool:
    """Delete a trajectory and all associated data"""
    try:
        # First, manually delete waypoints and obstacles to avoid FK constraint issues
        db.query(Waypoint).filter(Waypoint.trajectory_id == trajectory_id).delete()
        db.query(Obstacle).filter(Obstacle.trajectory_id == trajectory_id).delete()
        
        # Delete from spatial index if available
        try:
            _remove_from_spatial_index(db, trajectory_id)
        except Exception as e:
            print(f"Warning: Could not remove from spatial index: {e}")
        
        # Now delete the trajectory
        result = db.query(TrajectoryMeta).filter(TrajectoryMeta.id == trajectory_id).delete()
        
        if result == 0:
            db.rollback()
            return False
        
        db.commit()
        return True
        
    except Exception as e:
        db.rollback()
        print(f"Error deleting trajectory: {e}")
        return False

def query_trajectories_by_bbox(
    db: Session,
    bbox: BoundingBox
) -> List[int]:
    """Query trajectory IDs that have waypoints within bounding box"""
    
    # Try R-Tree first if available
    try:
        result = db.execute(text("""
            SELECT DISTINCT w.trajectory_id 
            FROM waypoint w, waypoint_rtree r
            WHERE w.id = r.id
            AND r.min_x <= :max_x AND r.max_x >= :min_x
            AND r.min_y <= :max_y AND r.max_y >= :min_y
        """), {
            'min_x': bbox.min_x, 'max_x': bbox.max_x,
            'min_y': bbox.min_y, 'max_y': bbox.max_y
        })
        return [row[0] for row in result]
    except Exception:
        # Fallback to regular query
        result = (db.query(Waypoint.trajectory_id)
                 .filter(
                     and_(
                         Waypoint.x >= bbox.min_x,
                         Waypoint.x <= bbox.max_x,
                         Waypoint.y >= bbox.min_y,
                         Waypoint.y <= bbox.max_y
                     )
                 ).distinct().all())
        return [row[0] for row in result]

def _update_spatial_index(db: Session, trajectory_id: int, waypoints: List[Waypoint]):
    """Update R-Tree spatial index with waypoints"""
    try:
        for wp in waypoints:
            # Insert bounding box (point has same min/max coordinates)
            db.execute(text("""
                INSERT OR REPLACE INTO waypoint_rtree 
                (id, min_x, max_x, min_y, max_y)
                VALUES (:id, :x, :x, :y, :y)
            """), {
                'id': wp.id,
                'x': wp.x,
                'y': wp.y
            })
        db.commit()
    except Exception:
        # R-Tree might not be available
        pass

def _remove_from_spatial_index(db: Session, trajectory_id: int):
    """Remove trajectory waypoints from spatial index"""
    try:
        db.execute(text("""
            DELETE FROM waypoint_rtree 
            WHERE id IN (
                SELECT id FROM waypoint WHERE trajectory_id = :trajectory_id
            )
        """), {'trajectory_id': trajectory_id})
        db.commit()
    except Exception:
        # R-Tree might not be available
        pass

def get_database_stats(db: Session) -> dict:
    """Get basic database statistics"""
    stats = {}
    
    stats['trajectory_count'] = db.query(TrajectoryMeta).count()
    stats['waypoint_count'] = db.query(Waypoint).count()
    stats['obstacle_count'] = db.query(Obstacle).count()
    
    # Average waypoints per trajectory
    avg_result = db.query(func.avg(TrajectoryMeta.waypoint_count)).scalar()
    stats['avg_waypoints_per_trajectory'] = round(avg_result or 0, 2)
    
    return stats