"""
Coverage planning algorithms for robotic path planning - Simplified robust version
"""
import math
from typing import List, Dict, Tuple, Optional
import numpy as np

class CoveragePlanner:
    """Simple and robust coverage planner"""
    
    def __init__(self, resolution: float = 0.1):
        self.resolution = resolution
    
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
        """
        waypoints = []
        seq = 0
        
        # Choose sweep direction based on aspect ratio
        if wall_width >= wall_height:
            # Horizontal sweep (sweep along X at each Y)
            y_step = self.resolution
            x_step = self.resolution
            
            y = start_y
            while y < wall_height:
                x_positions = []
                x = start_x
                while x < wall_width:
                    x_positions.append(x)
                    x += x_step
                
                # Alternate direction for boustrophedon
                y_index = int(round(y / y_step))
                if y_index % 2 == 1:
                    x_positions.reverse()
                
                for x in x_positions:
                    # Check if point is valid (not in obstacle)
                    if self._is_valid_point(x, y, obstacles, wall_width, wall_height):
                        theta = 0.0 if y_index % 2 == 0 else math.pi
                        waypoints.append({
                            'x': float(x),
                            'y': float(y),
                            'theta': theta,
                            't': seq * 1.0,
                            'seq': seq
                        })
                        seq += 1
                
                y += y_step
        else:
            # Vertical sweep (sweep along Y at each X)
            x_step = self.resolution
            y_step = self.resolution
            
            x = start_x
            while x < wall_width:
                y_positions = []
                y = start_y
                while y < wall_height:
                    y_positions.append(y)
                    y += y_step
                
                # Alternate direction for boustrophedon
                x_index = int(round(x / x_step))
                if x_index % 2 == 1:
                    y_positions.reverse()
                
                for y in y_positions:
                    # Check if point is valid (not in obstacle)
                    if self._is_valid_point(x, y, obstacles, wall_width, wall_height):
                        theta = math.pi/2 if x_index % 2 == 0 else -math.pi/2
                        waypoints.append({
                            'x': float(x),
                            'y': float(y),
                            'theta': theta,
                            't': seq * 1.0,
                            'seq': seq
                        })
                        seq += 1
                
                x += x_step
        
        return waypoints
    
    def _is_valid_point(
        self, 
        x: float, 
        y: float, 
        obstacles: List[Dict], 
        wall_width: float, 
        wall_height: float
    ) -> bool:
        """Check if point is valid (within bounds and not in obstacle)"""
        
        # Check bounds
        if x < 0 or x >= wall_width or y < 0 or y >= wall_height:
            return False
        
        # Check obstacles
        for obs in obstacles:
            obs_min_x = obs['x'] - obs['width'] / 2
            obs_max_x = obs['x'] + obs['width'] / 2
            obs_min_y = obs['y'] - obs['height'] / 2
            obs_max_y = obs['y'] + obs['height'] / 2
            
            # Add small buffer to avoid boundary issues
            buffer = 0.01
            if (obs_min_x - buffer < x < obs_max_x + buffer and 
                obs_min_y - buffer < y < obs_max_y + buffer):
                return False
        
        return True
    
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
        
        for wp in waypoints:
            x, y = wp['x'], wp['y']
            
            # Check bounds
            if x < 0 or x >= wall_width or y < 0 or y >= wall_height:
                validation_result['stats']['waypoints_out_of_bounds'] += 1
                validation_result['errors'].append(f"Waypoint at ({x:.2f}, {y:.2f}) is out of bounds")
            
            # Check obstacle collision
            for obs in obstacles:
                obs_min_x = obs['x'] - obs['width'] / 2
                obs_max_x = obs['x'] + obs['width'] / 2
                obs_min_y = obs['y'] - obs['height'] / 2
                obs_max_y = obs['y'] + obs['height'] / 2
                
                if (obs_min_x <= x <= obs_max_x and obs_min_y <= y <= obs_max_y):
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
def create_planner(planner_type: str = "lawnmower", **kwargs) -> CoveragePlanner:
    """Create a planner instance"""
    if planner_type.lower() == "lawnmower":
        return CoveragePlanner(**kwargs)
    else:
        raise ValueError(f"Unknown planner type: {planner_type}")

# Example usage and testing
if __name__ == "__main__":
    # Test with sample case
    planner = create_planner("lawnmower", resolution=0.1)
    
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
    
    if validation['valid']:
        print("✅ Trajectory is valid!")
    else:
        print("❌ Trajectory has issues:")
        for error in validation['errors'][:5]:  # Show first 5 errors
            print(f"  - {error}")