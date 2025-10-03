"""
API routes for coverage planning
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from .database import get_db
from .models import (
    PlanRequest, PlanCreateResponse, TrajectoryMetaResponse, 
    TrajectoryDetailResponse, TrajectoryListResponse, TrajectoryQuery,
    WaypointQuery, BoundingBox
)
from .db_helpers import (
    create_trajectory_with_waypoints, get_trajectory_by_id,
    get_trajectory_with_details, list_trajectories, delete_trajectory,
    query_trajectories_by_bbox, get_database_stats
)
from .planner import create_planner

router = APIRouter(prefix="/api/v1", tags=["coverage_planning"])

@router.post("/plan", response_model=PlanCreateResponse)
async def create_plan(
    plan_request: PlanRequest,
    db: Session = Depends(get_db)
):
    """Create a new coverage plan"""
    try:
        # Create planner instance
        planner = create_planner(
            planner_type=plan_request.planner,
            resolution=plan_request.resolution
        )
        
        # Convert obstacles to list of dicts
        obstacles_list = [
            {
                'x': obs.x,
                'y': obs.y,
                'width': obs.width,
                'height': obs.height,
                'label': obs.label or ''
            }
            for obs in plan_request.obstacles
        ]
        
        # Generate trajectory
        waypoints = planner.plan_coverage(
            wall_width=plan_request.wall.width,
            wall_height=plan_request.wall.height,
            obstacles=obstacles_list
        )
        
        # Validate trajectory
        validation = planner.validate_trajectory(
            waypoints, obstacles_list, 
            plan_request.wall.width, plan_request.wall.height
        )
        
        if not validation['valid']:
            raise HTTPException(
                status_code=400,
                detail=f"Generated trajectory is invalid: {validation['errors'][:3]}"
            )
        
        # Store in database
        trajectory = create_trajectory_with_waypoints(
            db=db,
            plan_request=plan_request,
            waypoints=waypoints,
            obstacles=obstacles_list
        )
        
        return PlanCreateResponse(
            trajectory_id=trajectory.id,
            waypoint_count=len(waypoints),
            status="created"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/plan/{trajectory_id}", response_model=TrajectoryDetailResponse)
async def get_plan(
    trajectory_id: int,
    waypoint_query: WaypointQuery = Depends(),
    db: Session = Depends(get_db)
):
    """Get a specific plan by ID"""
    
    try:
        if waypoint_query.include_waypoints:
            trajectory = get_trajectory_with_details(
                db=db,
                trajectory_id=trajectory_id,
                waypoint_limit=waypoint_query.limit,
                waypoint_offset=waypoint_query.offset
            )
        else:
            trajectory = get_trajectory_by_id(db=db, trajectory_id=trajectory_id)
        
        if not trajectory:
            raise HTTPException(status_code=404, detail="Trajectory not found")
        
        # Convert to response model
        response_data = {
            "id": trajectory.id,
            "name": trajectory.name,
            "created_at": trajectory.created_at,
            "wall_width": trajectory.wall_width,
            "wall_height": trajectory.wall_height,
            "resolution": trajectory.resolution,
            "planner": trajectory.planner,
            "waypoint_count": trajectory.waypoint_count,
            "notes": trajectory.notes,
            "waypoints": [],
            "obstacles": []
        }
        
        if hasattr(trajectory, 'waypoints') and trajectory.waypoints:
            response_data["waypoints"] = [
                {
                    "id": wp.id,
                    "seq": wp.seq,
                    "x": wp.x,
                    "y": wp.y,
                    "theta": wp.theta,
                    "t": wp.t
                }
                for wp in trajectory.waypoints
            ]
        
        if hasattr(trajectory, 'obstacles') and trajectory.obstacles:
            response_data["obstacles"] = [
                {
                    "id": obs.id,
                    "x": obs.x,
                    "y": obs.y,
                    "width": obs.width,
                    "height": obs.height,
                    "label": obs.label
                }
                for obs in trajectory.obstacles
            ]
        
        return TrajectoryDetailResponse(**response_data)
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Log the error and return a 500 error
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error getting plan {trajectory_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/plan", response_model=TrajectoryListResponse)
async def list_plans(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    planner: Optional[str] = Query(None),
    min_waypoint_count: Optional[int] = Query(None, ge=0),
    created_after: Optional[datetime] = Query(None),
    created_before: Optional[datetime] = Query(None),
    bbox_min_x: Optional[float] = Query(None),
    bbox_max_x: Optional[float] = Query(None),
    bbox_min_y: Optional[float] = Query(None),
    bbox_max_y: Optional[float] = Query(None),
    db: Session = Depends(get_db)
):
    """List trajectories with filtering and pagination"""
    
    # Build query parameters
    bbox = None
    if all(coord is not None for coord in [bbox_min_x, bbox_max_x, bbox_min_y, bbox_max_y]):
        bbox = BoundingBox(
            min_x=bbox_min_x, max_x=bbox_max_x,
            min_y=bbox_min_y, max_y=bbox_max_y
        )
    
    query_params = TrajectoryQuery(
        page=page,
        limit=limit,
        bbox=bbox,
        min_waypoint_count=min_waypoint_count,
        planner=planner,
        created_after=created_after,
        created_before=created_before
    )
    
    try:
        trajectories, total = list_trajectories(db=db, query_params=query_params)
        
        trajectory_responses = [
            TrajectoryMetaResponse(
                id=t.id,
                name=t.name,
                created_at=t.created_at,
                wall_width=t.wall_width,
                wall_height=t.wall_height,
                resolution=t.resolution,
                planner=t.planner,
                waypoint_count=t.waypoint_count,
                notes=t.notes
            )
            for t in trajectories
        ]
        
        return TrajectoryListResponse(
            trajectories=trajectory_responses,
            total=total,
            page=page,
            limit=limit
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/plan/{trajectory_id}")
async def delete_plan(
    trajectory_id: int,
    db: Session = Depends(get_db)
):
    """Delete a trajectory plan"""
    
    success = delete_trajectory(db=db, trajectory_id=trajectory_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Trajectory not found")
    
    return {"message": f"Trajectory {trajectory_id} deleted successfully"}

@router.get("/plan/{trajectory_id}/bbox")
async def query_by_bbox(
    min_x: float = Query(...),
    max_x: float = Query(...),
    min_y: float = Query(...),
    max_y: float = Query(...),
    db: Session = Depends(get_db)
):
    """Query trajectories by bounding box"""
    
    bbox = BoundingBox(min_x=min_x, max_x=max_x, min_y=min_y, max_y=max_y)
    
    try:
        trajectory_ids = query_trajectories_by_bbox(db=db, bbox=bbox)
        
        return {
            "bbox": {
                "min_x": min_x, "max_x": max_x,
                "min_y": min_y, "max_y": max_y
            },
            "trajectory_ids": trajectory_ids,
            "count": len(trajectory_ids)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get database statistics"""
    
    try:
        stats = get_database_stats(db=db)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))