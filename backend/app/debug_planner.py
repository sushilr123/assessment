"""
Debug script to test the planner
"""
from planner import create_planner, Rectangle

# Test with sample case
planner = create_planner("lawnmower", resolution=0.25)

# 5m x 5m wall with window obstacle at center
obstacles = [
    {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': 'window'}
]

# Check obstacle rectangle
obs_rect = Rectangle(2.5, 2.5, 0.5, 0.5)
print(f"Obstacle bounds: x=[{obs_rect.min_x}, {obs_rect.max_x}], y=[{obs_rect.min_y}, {obs_rect.max_y}]")

# Test problematic point
test_x, test_y = 2.40, 2.25
print(f"Point ({test_x}, {test_y}) inside obstacle: {obs_rect.contains_point(test_x, test_y)}")

# Check intersection for y=2.25
intersection = obs_rect.intersects_line(2.25, is_horizontal=True, buffer=0.05)
print(f"Intersection at y=2.25: {intersection}")

waypoints = planner.plan_coverage(5.0, 5.0, obstacles)
print(f"Generated {len(waypoints)} waypoints")

# Show waypoints around the obstacle
print("\nWaypoints near obstacle area:")
for wp in waypoints:
    if 2.0 <= wp['x'] <= 3.0 and 2.0 <= wp['y'] <= 3.0:
        inside = any(Rectangle(o['x'], o['y'], o['width'], o['height']).contains_point(wp['x'], wp['y']) for o in obstacles)
        print(f"  ({wp['x']:.2f}, {wp['y']:.2f}) - Inside: {inside}")