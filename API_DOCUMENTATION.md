# Coverage Planning API Documentation

## Overview

The Coverage Planning API provides endpoints for creating, managing, and querying robot trajectory plans. The API follows REST principles and returns JSON responses.

**Base URL**: `http://127.0.0.1:8000`  
**API Version**: v1  
**Content-Type**: `application/json`

## Authentication

Currently, no authentication is required for API access.

## Endpoints

### System Health

#### GET /health

Returns system health status.

**Response**:

```json
{
  "status": "ok",
  "timestamp": 1234567890.123
}
```

#### GET /metrics

Returns server performance metrics.

**Response**:

```json
{
  "total_requests": 150,
  "last_100_requests": {
    "count": 100,
    "avg_duration_ms": 25.4
  }
}
```

### Coverage Plans

#### POST /api/v1/plan

Creates a new coverage trajectory plan.

**Request Body**:

```json
{
  "name": "Living Room Coverage",
  "wall": {
    "width": 10.0,
    "height": 8.0
  },
  "obstacles": [
    {
      "x": 3.0,
      "y": 2.0,
      "width": 1.5,
      "height": 1.0,
      "label": "Table"
    }
  ],
  "planner": "lawnmower",
  "resolution": 0.5,
  "notes": "Optional description"
}
```

**Response**:

```json
{
  "trajectory_id": 1,
  "waypoint_count": 320,
  "status": "created"
}
```

**Status Codes**:

- `200`: Success
- `422`: Invalid request data

#### GET /api/v1/plan/{trajectory_id}

Retrieves a specific trajectory plan.

**Query Parameters**:

- `include_waypoints` (boolean): Include waypoint data (default: false)
- `limit` (integer): Max waypoints to return (default: 100)
- `offset` (integer): Waypoint offset for pagination (default: 0)

**Example**: `GET /api/v1/plan/1?include_waypoints=true&limit=50`

**Response**:

```json
{
  "id": 1,
  "name": "Living Room Coverage",
  "created_at": "2024-01-15T10:30:00Z",
  "wall_width": 10.0,
  "wall_height": 8.0,
  "resolution": 0.5,
  "planner": "lawnmower",
  "waypoint_count": 320,
  "notes": "Optional description",
  "waypoints": [
    {
      "id": 1,
      "seq": 0,
      "x": 0.0,
      "y": 0.0,
      "theta": 0.0,
      "t": 0.0
    }
  ],
  "obstacles": [
    {
      "id": 1,
      "x": 3.0,
      "y": 2.0,
      "width": 1.5,
      "height": 1.0,
      "label": "Table"
    }
  ]
}
```

**Status Codes**:

- `200`: Success
- `404`: Trajectory not found

#### GET /api/v1/plan

Lists all trajectory plans with optional filtering.

**Query Parameters**:

- `page` (integer): Page number (default: 1)
- `limit` (integer): Items per page (default: 20)
- `planner` (string): Filter by planner type
- `min_waypoint_count` (integer): Minimum waypoint count filter
- `max_waypoint_count` (integer): Maximum waypoint count filter

**Example**: `GET /api/v1/plan?page=1&limit=10&planner=lawnmower`

**Response**:

```json
{
  "trajectories": [
    {
      "id": 1,
      "name": "Living Room Coverage",
      "created_at": "2024-01-15T10:30:00Z",
      "planner": "lawnmower",
      "waypoint_count": 320,
      "wall_width": 10.0,
      "wall_height": 8.0
    }
  ],
  "total": 5,
  "page": 1,
  "limit": 10
}
```

#### DELETE /api/v1/plan/{trajectory_id}

Deletes a trajectory plan and all associated data.

**Response**:

```json
{
  "message": "Trajectory 1 deleted successfully"
}
```

**Status Codes**:

- `200`: Success
- `404`: Trajectory not found

### Statistics

#### GET /api/v1/stats

Returns database statistics.

**Response**:

```json
{
  "trajectory_count": 5,
  "waypoint_count": 1250,
  "obstacle_count": 12
}
```

## Data Models

### Wall

```json
{
  "width": 10.0, // meters
  "height": 8.0 // meters
}
```

### Obstacle

```json
{
  "x": 3.0, // meters from origin
  "y": 2.0, // meters from origin
  "width": 1.5, // meters
  "height": 1.0, // meters
  "label": "Table" // optional description
}
```

### Waypoint

```json
{
  "id": 1, // unique identifier
  "seq": 0, // sequence number in trajectory
  "x": 0.0, // meters from origin
  "y": 0.0, // meters from origin
  "theta": 0.0, // robot heading in radians
  "t": 0.0 // time in seconds
}
```

## Error Handling

### Error Response Format

```json
{
  "detail": "Error description",
  "type": "validation_error",
  "errors": [
    {
      "loc": ["field_name"],
      "msg": "Field is required",
      "type": "missing"
    }
  ]
}
```

### Common Error Codes

- **400 Bad Request**: Invalid request format
- **404 Not Found**: Resource not found
- **422 Unprocessable Entity**: Validation errors
- **500 Internal Server Error**: Server error

## Rate Limiting

Currently, no rate limiting is implemented. For production use, consider implementing rate limiting based on your requirements.

## Coverage Planning Algorithm

### Lawnmower Pattern

The system uses a lawnmower (boustrophedon) pattern algorithm:

1. **Grid Generation**: Creates waypoints based on resolution
2. **Obstacle Avoidance**: Skips waypoints inside obstacles
3. **Path Optimization**: Generates back-and-forth pattern
4. **Boundary Respect**: Ensures coverage within wall boundaries

### Parameters

- **Resolution**: 0.1 to 1.0 meters (waypoint spacing)
- **Pattern**: Currently supports "lawnmower" type
- **Obstacle Handling**: Rectangular obstacle avoidance

## Examples

### Create a Simple Plan

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/plan" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Simple Room",
    "wall": {"width": 5.0, "height": 5.0},
    "obstacles": [],
    "planner": "lawnmower",
    "resolution": 0.5
  }'
```

### Get Plan with Waypoints

```bash
curl "http://127.0.0.1:8000/api/v1/plan/1?include_waypoints=true&limit=10"
```

### List All Plans

```bash
curl "http://127.0.0.1:8000/api/v1/plan?page=1&limit=5"
```

### Delete a Plan

```bash
curl -X DELETE "http://127.0.0.1:8000/api/v1/plan/1"
```

## Interactive API Documentation

Visit `http://127.0.0.1:8000/docs` for interactive Swagger UI documentation where you can test endpoints directly in your browser.
