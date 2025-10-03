"""
Test if waypoint is actually inside obstacle
"""
from planner import Rectangle

# Check the specific waypoint
obs = Rectangle(2.5, 2.5, 0.5, 0.5)
point_x, point_y = 2.40, 2.25

print(f"Obstacle: center=({obs.x}, {obs.y}), size=({obs.width}x{obs.height})")
print(f"Obstacle bounds: x=[{obs.min_x}, {obs.max_x}], y=[{obs.min_y}, {obs.max_y}]")
print(f"Point: ({point_x}, {point_y})")
print(f"Is inside: {obs.contains_point(point_x, point_y)}")

# Manual check
inside_x = obs.min_x <= point_x <= obs.max_x
inside_y = obs.min_y <= point_y <= obs.max_y
print(f"Manual check: x in [{obs.min_x}, {obs.max_x}]: {inside_x}")
print(f"Manual check: y in [{obs.min_y}, {obs.max_y}]: {inside_y}")
print(f"Manual check result: {inside_x and inside_y}")

# Check edge case
print(f"Point exactly on boundary: x=2.25: {obs.contains_point(2.25, 2.25)}")
print(f"Point exactly on boundary: x=2.75: {obs.contains_point(2.75, 2.25)}")