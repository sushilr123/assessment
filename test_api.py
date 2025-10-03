"""
Test script for the Coverage Planning API
"""
import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    print("🧪 Testing Coverage Planning API")
    
    # Test 1: Health check
    print("\n1. Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Health check: {response.status_code} - {response.json()}")
    
    # Test 2: Create a plan
    print("\n2. Creating a coverage plan...")
    plan_data = {
        "name": "test_plan_5x5",
        "wall": {
            "width": 5.0,
            "height": 5.0
        },
        "obstacles": [
            {
                "x": 2.5,
                "y": 2.5,
                "width": 0.5,
                "height": 0.5,
                "label": "window"
            }
        ],
        "planner": "lawnmower",
        "resolution": 0.25,
        "notes": "Test plan with a window obstacle"
    }
    
    response = requests.post(f"{BASE_URL}/api/v1/plan", json=plan_data)
    print(f"Create plan: {response.status_code}")
    if response.status_code == 200:
        plan_result = response.json()
        print(f"Created trajectory ID: {plan_result['trajectory_id']}")
        print(f"Waypoint count: {plan_result['waypoint_count']}")
        trajectory_id = plan_result['trajectory_id']
    else:
        print(f"Error: {response.text}")
        return
    
    # Test 3: Get plan details
    print(f"\n3. Getting plan details for trajectory {trajectory_id}...")
    response = requests.get(
        f"{BASE_URL}/api/v1/plan/{trajectory_id}",
        params={"include_waypoints": True, "limit": 10}
    )
    print(f"Get plan: {response.status_code}")
    if response.status_code == 200:
        plan_details = response.json()
        print(f"Plan name: {plan_details['name']}")
        print(f"Wall dimensions: {plan_details['wall_width']}x{plan_details['wall_height']}m")
        print(f"Total waypoints: {plan_details['waypoint_count']}")
        print(f"Returned waypoints: {len(plan_details['waypoints'])}")
        print(f"Obstacles: {len(plan_details['obstacles'])}")
        if plan_details['waypoints']:
            wp = plan_details['waypoints'][0]
            print(f"First waypoint: ({wp['x']:.2f}, {wp['y']:.2f}) θ={wp['theta']:.2f}")
    else:
        print(f"Error: {response.text}")
    
    # Test 4: List plans
    print("\n4. Listing all plans...")
    response = requests.get(f"{BASE_URL}/api/v1/plan")
    print(f"List plans: {response.status_code}")
    if response.status_code == 200:
        plans_list = response.json()
        print(f"Total plans: {plans_list['total']}")
        print(f"Plans on page {plans_list['page']}: {len(plans_list['trajectories'])}")
    else:
        print(f"Error: {response.text}")
    
    # Test 5: Query by bounding box
    print("\n5. Testing bounding box query...")
    response = requests.get(
        f"{BASE_URL}/api/v1/plan/{trajectory_id}/bbox",
        params={
            "min_x": 0.0, "max_x": 2.0,
            "min_y": 0.0, "max_y": 2.0
        }
    )
    print(f"Bbox query: {response.status_code}")
    if response.status_code == 200:
        bbox_result = response.json()
        print(f"Trajectories in bbox: {bbox_result['count']}")
        print(f"Trajectory IDs: {bbox_result['trajectory_ids']}")
    else:
        print(f"Error: {response.text}")
    
    # Test 6: Get database stats
    print("\n6. Getting database statistics...")
    response = requests.get(f"{BASE_URL}/api/v1/stats")
    print(f"Stats: {response.status_code}")
    if response.status_code == 200:
        stats = response.json()
        print(f"Database stats: {stats}")
    else:
        print(f"Error: {response.text}")
    
    # Test 7: Delete plan (optional)
    print(f"\n7. Deleting plan {trajectory_id}...")
    response = requests.delete(f"{BASE_URL}/api/v1/plan/{trajectory_id}")
    print(f"Delete plan: {response.status_code}")
    if response.status_code == 200:
        delete_result = response.json()
        print(f"Delete result: {delete_result['message']}")
    else:
        print(f"Error: {response.text}")
    
    print("\n✅ API testing completed!")

if __name__ == "__main__":
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to the server. Make sure it's running on http://127.0.0.1:8000")
    except Exception as e:
        print(f"❌ Test failed with error: {e}")