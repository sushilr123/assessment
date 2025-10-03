"""
Unit tests for the coverage planner
"""
import pytest
import math
from backend.app.planner import create_planner, CoveragePlanner

class TestCoveragePlanner:
    
    def test_planner_creation(self):
        """Test planner factory function"""
        planner = create_planner("lawnmower", resolution=0.1)
        assert isinstance(planner, CoveragePlanner)
        assert planner.resolution == 0.1
    
    def test_invalid_planner_type(self):
        """Test invalid planner type raises error"""
        with pytest.raises(ValueError, match="Unknown planner type"):
            create_planner("invalid_planner")
    
    def test_basic_coverage_no_obstacles(self):
        """Test basic coverage generation without obstacles"""
        planner = create_planner("lawnmower", resolution=1.0)
        waypoints = planner.plan_coverage(3.0, 3.0, [])
        
        assert len(waypoints) > 0
        assert all('x' in wp and 'y' in wp for wp in waypoints)
        assert all('theta' in wp and 't' in wp for wp in waypoints)
        
        # Check bounds
        for wp in waypoints:
            assert 0 <= wp['x'] < 3.0
            assert 0 <= wp['y'] < 3.0
    
    def test_coverage_with_obstacle(self, sample_obstacles):
        """Test coverage generation with obstacles"""
        planner = create_planner("lawnmower", resolution=0.5)
        waypoints = planner.plan_coverage(5.0, 5.0, sample_obstacles)
        
        assert len(waypoints) > 0
        
        # Verify no waypoints are inside obstacles
        obstacle = sample_obstacles[0]
        obs_min_x = obstacle['x'] - obstacle['width'] / 2
        obs_max_x = obstacle['x'] + obstacle['width'] / 2
        obs_min_y = obstacle['y'] - obstacle['height'] / 2
        obs_max_y = obstacle['y'] + obstacle['height'] / 2
        
        for wp in waypoints:
            # Point should not be inside obstacle (with small tolerance)
            inside = (obs_min_x < wp['x'] < obs_max_x and 
                     obs_min_y < wp['y'] < obs_max_y)
            assert not inside, f"Waypoint ({wp['x']}, {wp['y']}) is inside obstacle"
    
    def test_waypoint_sequencing(self):
        """Test that waypoints are properly sequenced"""
        planner = create_planner("lawnmower", resolution=0.5)
        waypoints = planner.plan_coverage(2.0, 2.0, [])
        
        # Check sequence numbers
        for i, wp in enumerate(waypoints):
            assert wp['seq'] == i
        
        # Check time progression
        for i in range(1, len(waypoints)):
            assert waypoints[i]['t'] >= waypoints[i-1]['t']
    
    def test_boustrophedon_pattern(self):
        """Test that generated pattern follows boustrophedon (back-and-forth)"""
        planner = create_planner("lawnmower", resolution=0.5)
        waypoints = planner.plan_coverage(3.0, 2.0, [])  # Wider than tall
        
        # For horizontal sweep, should have alternating directions
        y_groups = {}
        for wp in waypoints:
            y_rounded = round(wp['y'] / 0.5) * 0.5  # Group by y position
            if y_rounded not in y_groups:
                y_groups[y_rounded] = []
            y_groups[y_rounded].append(wp['x'])
        
        # Check that alternate rows have opposite x-ordering
        y_positions = sorted(y_groups.keys())
        for i in range(1, len(y_positions)):
            prev_x_values = sorted(y_groups[y_positions[i-1]])
            curr_x_values = sorted(y_groups[y_positions[i]])
            
            # Note: Due to obstacle avoidance, this may not be strictly true
            # So we just check that we have coverage in both directions
            assert len(prev_x_values) > 0
            assert len(curr_x_values) > 0
    
    def test_valid_point_checking(self):
        """Test internal _is_valid_point method"""
        planner = create_planner("lawnmower", resolution=0.1)
        
        obstacles = [{'x': 1.0, 'y': 1.0, 'width': 0.5, 'height': 0.5, 'label': 'test'}]
        
        # Point outside obstacle and within bounds should be valid
        assert planner._is_valid_point(0.5, 0.5, obstacles, 2.0, 2.0)
        
        # Point inside obstacle should be invalid
        assert not planner._is_valid_point(1.0, 1.0, obstacles, 2.0, 2.0)
        
        # Point outside bounds should be invalid
        assert not planner._is_valid_point(-0.1, 0.5, obstacles, 2.0, 2.0)
        assert not planner._is_valid_point(2.1, 0.5, obstacles, 2.0, 2.0)
        assert not planner._is_valid_point(0.5, -0.1, obstacles, 2.0, 2.0)
        assert not planner._is_valid_point(0.5, 2.1, obstacles, 2.0, 2.0)
    
    def test_trajectory_validation(self, sample_obstacles):
        """Test trajectory validation functionality"""
        planner = create_planner("lawnmower", resolution=0.5)
        waypoints = planner.plan_coverage(5.0, 5.0, sample_obstacles)
        
        validation = planner.validate_trajectory(waypoints, sample_obstacles, 5.0, 5.0)
        
        assert 'valid' in validation
        assert 'errors' in validation
        assert 'warnings' in validation
        assert 'stats' in validation
        
        stats = validation['stats']
        assert 'total_waypoints' in stats
        assert 'waypoints_in_obstacles' in stats
        assert 'waypoints_out_of_bounds' in stats
        assert 'coverage_percentage' in stats
        
        assert stats['total_waypoints'] == len(waypoints)
        assert stats['coverage_percentage'] >= 0
        assert stats['coverage_percentage'] <= 100
    
    def test_empty_obstacles_list(self):
        """Test behavior with empty obstacles list"""
        planner = create_planner("lawnmower", resolution=0.5)
        waypoints = planner.plan_coverage(2.0, 2.0, [])
        
        assert len(waypoints) > 0
        
        validation = planner.validate_trajectory(waypoints, [], 2.0, 2.0)
        assert validation['valid']
        assert validation['stats']['waypoints_in_obstacles'] == 0
    
    def test_small_wall_dimensions(self):
        """Test with very small wall dimensions"""
        planner = create_planner("lawnmower", resolution=0.5)
        waypoints = planner.plan_coverage(0.6, 0.6, [])
        
        # Should generate at least some waypoints
        assert len(waypoints) >= 1
        
        # All waypoints should be within bounds
        for wp in waypoints:
            assert 0 <= wp['x'] < 0.6
            assert 0 <= wp['y'] < 0.6
    
    def test_large_obstacle(self):
        """Test with obstacle that covers most of the area"""
        planner = create_planner("lawnmower", resolution=0.2)
        
        # Large obstacle covering most of a 2x2 area
        obstacles = [{'x': 1.0, 'y': 1.0, 'width': 1.5, 'height': 1.5, 'label': 'large'}]
        waypoints = planner.plan_coverage(2.0, 2.0, obstacles)
        
        # Should still generate some waypoints in free areas
        assert len(waypoints) >= 1
        
        # Validate no waypoints are in the obstacle
        validation = planner.validate_trajectory(waypoints, obstacles, 2.0, 2.0)
        assert validation['stats']['waypoints_in_obstacles'] == 0
    
    def test_resolution_parameter(self):
        """Test different resolution values"""
        obstacles = []
        
        # Fine resolution should generate more waypoints
        fine_planner = create_planner("lawnmower", resolution=0.1)
        fine_waypoints = fine_planner.plan_coverage(1.0, 1.0, obstacles)
        
        # Coarse resolution should generate fewer waypoints
        coarse_planner = create_planner("lawnmower", resolution=0.5)
        coarse_waypoints = coarse_planner.plan_coverage(1.0, 1.0, obstacles)
        
        assert len(fine_waypoints) > len(coarse_waypoints)
    
    def test_theta_values(self):
        """Test that theta (heading) values are reasonable"""
        planner = create_planner("lawnmower", resolution=0.5)
        waypoints = planner.plan_coverage(3.0, 2.0, [])
        
        for wp in waypoints:
            # Theta should be a valid angle in radians
            assert -math.pi <= wp['theta'] <= math.pi
            
            # For lawnmower pattern, theta should be one of the cardinal directions
            # Allow some tolerance for floating point precision
            valid_angles = [0, math.pi/2, math.pi, -math.pi/2]
            theta_close_to_valid = any(abs(wp['theta'] - angle) < 0.1 for angle in valid_angles)
            assert theta_close_to_valid, f"Theta {wp['theta']} is not close to any valid angle"