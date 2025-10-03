"""
Coverage planning algorithms for robotic path planning
"""
import math
from typing import List, Dict, Tuple, Optional
import numpy as np

class Rectangle:
    """Helper class for rectangle operations"""
    def __init__(self, x: float, y: float, width: float, height: float):
        self.x = x  # center x
        self.y = y  # center y
        self.width = width
        self.height = height
    
    @property
    def min_x(self) -> float:
        return self.x - self.width / 2
    
    @property
    def max_x(self) -> float:
        return self.x + self.width / 2
    
    @property
    def min_y(self) -> float:
        return self.y - self.height / 2
    
    @property
    def max_y(self) -> float:
        return self.y + self.height / 2
    
    def contains_point(self, px: float, py: float, buffer: float = 0.0) -> bool:
        """Check if point is inside rectangle (with optional buffer)"""
        return (self.min_x - buffer <= px <= self.max_x + buffer and
                self.min_y - buffer <= py <= self.max_y + buffer)
    
    def intersects_line(self, line_coord: float, is_horizontal: bool, buffer: float = 0.0) -> Optional[Tuple[float, float]]:
        """Check if horizontal/vertical line intersects rectangle"""
        if is_horizontal:
            # Horizontal line at y = line_coord
            if self.min_y - buffer < line_coord < self.max_y + buffer:
                return (self.min_x - buffer, self.max_x + buffer)
        else:
            # Vertical line at x = line_coord
            if self.min_x - buffer < line_coord < self.max_x + buffer:
                return (self.min_y - buffer, self.max_y + buffer)
        return None

class Interval:
    """Helper class for interval operations"""
    def __init__(self, start: float, end: float):
        self.start = min(start, end)
        self.end = max(start, end)
    
    def __repr__(self):
        return f"Interval({self.start}, {self.end})"
    
    def length(self) -> float:
        return self.end - self.start
    
    def overlaps(self, other: 'Interval') -> bool:
        return self.start < other.end and other.start < self.end

def merge_intervals(intervals: List[Interval]) -> List[Interval]:
    """Merge overlapping intervals"""
    if not intervals:
        return []
    
    # Sort by start position
    sorted_intervals = sorted(intervals, key=lambda x: x.start)
    merged = [sorted_intervals[0]]
    
    for current in sorted_intervals[1:]:
        last = merged[-1]
        if current.start <= last.end:
            # Overlapping intervals, merge them
            merged[-1] = Interval(last.start, max(last.end, current.end))
        else:
            merged.append(current)
    
    return merged

def subtract_intervals(total_interval: Interval, blocked_intervals: List[Interval]) -> List[Interval]:
    """Subtract blocked intervals from total interval to get free intervals"""
    if not blocked_intervals:
        return [total_interval]
    
    # Merge overlapping blocked intervals first
    merged_blocked = merge_intervals(blocked_intervals)
    
    free_intervals = []
    current_start = total_interval.start
    
    for blocked in merged_blocked:
        # Add free space before this blocked interval
        if current_start < blocked.start:
            free_intervals.append(Interval(current_start, blocked.start))
        
        # Move past this blocked interval
        current_start = max(current_start, blocked.end)
    
    # Add remaining free space after last blocked interval
    if current_start < total_interval.end:
        free_intervals.append(Interval(current_start, total_interval.end))
    
    return free_intervals

class LawnmowerPlanner:
    """Lawnmower (boustrophedon) coverage planner"""
    
    def __init__(self, resolution: float = 0.1, buffer: float = 0.05):
        self.resolution = resolution
        self.buffer = buffer  # Safety buffer around obstacles
    
    def plan_coverage(
        self,
        wall_width: float,
        wall_height: float,
        obstacles: List[Dict],
        start_x: float = 0.0,
        start_y: float = 0.0
    ) -> List[Dict]:
        """
        Generate lawnmower coverage pattern
        
        Args:
            wall_width: Wall width in meters
            wall_height: Wall height in meters  
            obstacles: List of obstacle dicts with x, y, width, height
            start_x: Starting x position
            start_y: Starting y position
            
        Returns:
            List of waypoint dicts with x, y, theta, t
        """
        
        # Convert obstacles to Rectangle objects
        obstacle_rects = []
        for obs in obstacles:
            obstacle_rects.append(Rectangle(
                obs['x'], obs['y'], obs['width'], obs['height']
            ))
        
        # Choose sweep direction based on aspect ratio
        if wall_width >= wall_height:
            # Sweep along Y-axis (horizontal lines)
            return self._plan_horizontal_sweep(
                wall_width, wall_height, obstacle_rects, start_x, start_y
            )
        else:
            # Sweep along X-axis (vertical lines)
            return self._plan_vertical_sweep(
                wall_width, wall_height, obstacle_rects, start_x, start_y
            )
    
    def _plan_horizontal_sweep(
        self,
        wall_width: float,
        wall_height: float,
        obstacles: List[Rectangle],
        start_x: float,
        start_y: float
    ) -> List[Dict]:
        """Plan horizontal sweep pattern"""
        
        waypoints = []
        seq = 0
        
        # Generate horizontal scanlines (ensuring we stay within bounds)
        y_positions = np.arange(start_y, min(wall_height, start_y + wall_height), self.resolution)
        
        for i, y in enumerate(y_positions):
            # Find blocked intervals on this scanline
            blocked_intervals = []
            
            for obs in obstacles:
                intersection = obs.intersects_line(y, is_horizontal=True, buffer=self.buffer)
                if intersection:
                    blocked_intervals.append(Interval(intersection[0], intersection[1]))
            
            # Get free intervals
            total_interval = Interval(start_x, wall_width)
            free_intervals = subtract_intervals(total_interval, blocked_intervals)
            
            # Alternate direction for boustrophedon pattern
            if i % 2 == 1:
                free_intervals.reverse()
            
            # Generate waypoints for each free interval
            for interval in free_intervals:
                if interval.length() < self.resolution:
                    continue  # Skip very small intervals
                
                # Sample points along the interval
                x_positions = np.arange(interval.start, min(interval.end, wall_width), self.resolution)
                
                if i % 2 == 1:  # Reverse direction
                    x_positions = x_positions[::-1]
                
                for x in x_positions:
                    # Skip if too close to wall boundary
                    if x >= wall_width:
                        continue
                    
                    # Skip if point is inside any obstacle
                    inside_obstacle = any(obs.contains_point(x, y, buffer=0.0) for obs in obstacles)
                    if inside_obstacle:
                        continue
                    # Add transition waypoint if not continuous
                    if waypoints and not self._is_continuous(waypoints[-1], x, y):
                        transition_waypoints = self._generate_transition(waypoints[-1], x, y)
                        for twp in transition_waypoints:
                            waypoints.append({
                                'x': twp['x'],
                                'y': twp['y'], 
                                'theta': twp['theta'],
                                't': seq * 1.0,
                                'seq': seq
                            })
                            seq += 1
                    
                    # Calculate heading (direction of movement)
                    if i % 2 == 0:
                        theta = 0.0  # Moving right (positive X)
                    else:
                        theta = math.pi  # Moving left (negative X)
                    
                    waypoints.append({
                        'x': float(x),
                        'y': float(y),
                        'theta': theta,
                        't': seq * 1.0,
                        'seq': seq
                    })
                    seq += 1
        
        return waypoints
    
    def _plan_vertical_sweep(
        self,
        wall_width: float,
        wall_height: float,
        obstacles: List[Rectangle],
        start_x: float,
        start_y: float
    ) -> List[Dict]:
        """Plan vertical sweep pattern"""
        
        waypoints = []
        seq = 0
        
        # Generate vertical scanlines (ensuring we stay within bounds)
        x_positions = np.arange(start_x, min(wall_width, start_x + wall_width), self.resolution)
        
        for i, x in enumerate(x_positions):
            # Find blocked intervals on this scanline
            blocked_intervals = []
            
            for obs in obstacles:
                intersection = obs.intersects_line(x, is_horizontal=False, buffer=self.buffer)
                if intersection:
                    blocked_intervals.append(Interval(intersection[0], intersection[1]))
            
            # Get free intervals
            total_interval = Interval(start_y, wall_height)
            free_intervals = subtract_intervals(total_interval, blocked_intervals)
            
            # Alternate direction for boustrophedon pattern
            if i % 2 == 1:
                free_intervals.reverse()
            
            # Generate waypoints for each free interval
            for interval in free_intervals:
                if interval.length() < self.resolution:
                    continue  # Skip very small intervals
                
                # Sample points along the interval
                y_positions = np.arange(interval.start, min(interval.end, wall_height), self.resolution)
                
                if i % 2 == 1:  # Reverse direction
                    y_positions = y_positions[::-1]
                
                for y in y_positions:
                    # Skip if too close to wall boundary
                    if y >= wall_height:
                        continue
                    
                    # Skip if point is inside any obstacle
                    inside_obstacle = any(obs.contains_point(x, y, buffer=0.0) for obs in obstacles)
                    if inside_obstacle:
                        continue
                    # Add transition waypoint if not continuous
                    if waypoints and not self._is_continuous(waypoints[-1], x, y):
                        transition_waypoints = self._generate_transition(waypoints[-1], x, y)
                        for twp in transition_waypoints:
                            waypoints.append({
                                'x': twp['x'],
                                'y': twp['y'],
                                'theta': twp['theta'], 
                                't': seq * 1.0,
                                'seq': seq
                            })
                            seq += 1
                    
                    # Calculate heading (direction of movement)
                    if i % 2 == 0:
                        theta = math.pi / 2  # Moving up (positive Y)
                    else:
                        theta = -math.pi / 2  # Moving down (negative Y)
                    
                    waypoints.append({
                        'x': float(x),
                        'y': float(y),
                        'theta': theta,
                        't': seq * 1.0,
                        'seq': seq
                    })
                    seq += 1
        
        return waypoints
    
    def _is_continuous(self, last_waypoint: Dict, x: float, y: float, threshold: float = None) -> bool:
        """Check if new waypoint is continuous with last waypoint"""
        if threshold is None:
            threshold = self.resolution * 1.5
        
        dx = abs(x - last_waypoint['x'])
        dy = abs(y - last_waypoint['y'])
        distance = math.sqrt(dx*dx + dy*dy)
        
        return distance <= threshold
    
    def _generate_transition(self, last_waypoint: Dict, x: float, y: float) -> List[Dict]:
        """Generate transition waypoints between disconnected segments"""
        transitions = []
        
        # Simple straight-line transition
        start_x = last_waypoint['x']
        start_y = last_waypoint['y']
        
        # Calculate direction
        dx = x - start_x
        dy = y - start_y
        theta = math.atan2(dy, dx)
        
        # Add intermediate waypoint if distance is significant
        distance = math.sqrt(dx*dx + dy*dy)
        if distance > self.resolution * 2:
            mid_x = start_x + dx * 0.5
            mid_y = start_y + dy * 0.5
            
            transitions.append({
                'x': mid_x,
                'y': mid_y,
                'theta': theta,
                't': 0.0  # Will be set by caller
            })
        
        return transitions
    
    def validate_trajectory(
        self,
        waypoints: List[Dict],
        obstacles: List[Dict],
        wall_width: float,
        wall_height: float
    ) -> Dict:
        """Validate generated trajectory"""
        
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'stats': {
                'total_waypoints': len(waypoints),
                'waypoints_in_obstacles': 0,
                'waypoints_out_of_bounds': 0,
                'coverage_percentage': 0.0
            }
        }
        
        obstacle_rects = [Rectangle(obs['x'], obs['y'], obs['width'], obs['height']) 
                         for obs in obstacles]
        
        for wp in waypoints:
            x, y = wp['x'], wp['y']
            
            # Check bounds
            if x < 0 or x > wall_width or y < 0 or y > wall_height:
                validation_result['stats']['waypoints_out_of_bounds'] += 1
                validation_result['errors'].append(f"Waypoint at ({x:.2f}, {y:.2f}) is out of bounds")
            
            # Check obstacle collision
            for obs in obstacle_rects:
                if obs.contains_point(x, y):
                    validation_result['stats']['waypoints_in_obstacles'] += 1
                    validation_result['errors'].append(f"Waypoint at ({x:.2f}, {y:.2f}) is inside obstacle")
        
        # Calculate coverage estimate
        if waypoints:
            covered_area = len(waypoints) * (self.resolution ** 2)
            total_area = wall_width * wall_height
            obstacle_area = sum(obs['width'] * obs['height'] for obs in obstacles)
            free_area = total_area - obstacle_area
            
            if free_area > 0:
                validation_result['stats']['coverage_percentage'] = min(100.0, (covered_area / free_area) * 100)
        
        if validation_result['errors']:
            validation_result['valid'] = False
        
        return validation_result

# Factory function for different planners
def create_planner(planner_type: str = "lawnmower", **kwargs) -> LawnmowerPlanner:
    """Create a planner instance"""
    if planner_type.lower() == "lawnmower":
        return LawnmowerPlanner(**kwargs)
    else:
        raise ValueError(f"Unknown planner type: {planner_type}")

# Example usage and testing
if __name__ == "__main__":
    # Test with sample case
    planner = create_planner("lawnmower", resolution=0.25)
    
    # 5m x 5m wall with window obstacle
    obstacles = [
        {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': 'window'}
    ]
    
    waypoints = planner.plan_coverage(5.0, 5.0, obstacles)
    
    print(f"Generated {len(waypoints)} waypoints")
    print(f"First few waypoints:")
    for i, wp in enumerate(waypoints[:5]):
        print(f"  {i}: ({wp['x']:.2f}, {wp['y']:.2f}) theta={wp['theta']:.2f}")
    
    # Validate trajectory
    validation = planner.validate_trajectory(waypoints, obstacles, 5.0, 5.0)
    print(f"\nValidation result: {validation}")