"""
More detailed debug script
"""
from planner import create_planner, Rectangle

# Test the individual functions
planner = create_planner("lawnmower", resolution=0.25, buffer=0.05)

obstacles = [
    {'x': 2.5, 'y': 2.5, 'width': 0.5, 'height': 0.5, 'label': 'window'}
]

obstacle_rects = [Rectangle(obs['x'], obs['y'], obs['width'], obs['height']) for obs in obstacles]

# Test specific case
y = 2.25
print(f"Testing y = {y}")

# Check intersections
blocked_intervals = []
for obs in obstacle_rects:
    intersection = obs.intersects_line(y, is_horizontal=True, buffer=planner.buffer)
    print(f"Obstacle intersection: {intersection}")
    if intersection:
        from planner import Interval
        blocked_intervals.append(Interval(intersection[0], intersection[1]))

print(f"Blocked intervals: {blocked_intervals}")

# Test the interval subtraction
from planner import Interval, subtract_intervals
total_interval = Interval(0.0, 5.0)
free_intervals = subtract_intervals(total_interval, blocked_intervals)
print(f"Free intervals: {free_intervals}")

# Test sampling
import numpy as np
for interval in free_intervals:
    if interval.length() < planner.resolution:
        continue
    
    x_positions = np.arange(interval.start, min(interval.end, 5.0), planner.resolution)
    print(f"Sampling interval {interval}: {x_positions}")
    
    for x in x_positions:
        inside_obstacle = any(obs.contains_point(x, y, buffer=0.0) for obs in obstacle_rects)
        print(f"  Point ({x:.2f}, {y:.2f}) inside obstacle: {inside_obstacle}")