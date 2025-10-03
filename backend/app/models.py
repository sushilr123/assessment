"""
Pydantic models for API requests and responses
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

# Request models
class ObstacleInput(BaseModel):
    x: float = Field(..., description="Center X coordinate in meters")
    y: float = Field(..., description="Center Y coordinate in meters") 
    width: float = Field(..., description="Width in meters")
    height: float = Field(..., description="Height in meters")
    label: Optional[str] = Field(None, description="Optional label for the obstacle")

class WallInput(BaseModel):
    width: float = Field(..., description="Wall width in meters", gt=0)
    height: float = Field(..., description="Wall height in meters", gt=0)

class PlanRequest(BaseModel):
    name: str = Field(..., description="Name for the trajectory plan")
    wall: WallInput
    obstacles: List[ObstacleInput] = Field(default=[], description="List of rectangular obstacles")
    planner: str = Field(default="lawnmower", description="Planner algorithm to use")
    resolution: float = Field(default=0.1, description="Resolution/step size in meters", gt=0)
    notes: Optional[str] = Field(None, description="Optional notes about the plan")

# Response models
class WaypointResponse(BaseModel):
    id: int
    seq: int
    x: float
    y: float
    theta: float
    t: float

class ObstacleResponse(BaseModel):
    id: int
    x: float
    y: float
    width: float
    height: float
    label: Optional[str]

class TrajectoryMetaResponse(BaseModel):
    id: int
    name: str
    created_at: datetime
    wall_width: float
    wall_height: float
    resolution: float
    planner: str
    waypoint_count: int
    notes: Optional[str]

class TrajectoryDetailResponse(TrajectoryMetaResponse):
    waypoints: List[WaypointResponse] = []
    obstacles: List[ObstacleResponse] = []

class PlanCreateResponse(BaseModel):
    trajectory_id: int
    waypoint_count: int
    status: str = "created"

class TrajectoryListResponse(BaseModel):
    trajectories: List[TrajectoryMetaResponse]
    total: int
    page: int
    limit: int

# Query models
class BoundingBox(BaseModel):
    min_x: float
    max_x: float
    min_y: float
    max_y: float

class TrajectoryQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)
    bbox: Optional[BoundingBox] = None
    min_waypoint_count: Optional[int] = Field(None, ge=0)
    planner: Optional[str] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None

class WaypointQuery(BaseModel):
    include_waypoints: bool = Field(default=False)
    limit: int = Field(default=100, ge=1, le=10000)
    offset: int = Field(default=0, ge=0)