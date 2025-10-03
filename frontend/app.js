/**
 * Coverage Planning Visualizer JavaScript Application
 */

// Configuration
const CONFIG = {
  API_BASE_URL: "http://127.0.0.1:8000",
  CANVAS_PADDING: 50,
  GRID_COLOR: "#e9ecef",
  WALL_COLOR: "#495057",
  OBSTACLE_COLOR: "#dc3545",
  PATH_COLOR: "#007bff",
  ROBOT_COLOR: "#28a745",
  ROBOT_SIZE: 8,
};

// Global state
let currentPlan = null;
let currentWaypoints = [];
let playbackState = {
  isPlaying: false,
  currentIndex: 0,
  speed: 1.0,
  intervalId: null,
};

// Canvas and rendering
let canvas = null;
let ctx = null;
let canvasScale = 1;
let canvasOffsetX = 0;
let canvasOffsetY = 0;

// Initialize application
document.addEventListener("DOMContentLoaded", function () {
  initializeCanvas();
  initializeForm();
  addObstacle(); // Add one default obstacle
  showStatus("Ready to generate coverage plans", "info");
});

function initializeCanvas() {
  canvas = document.getElementById("visualizationCanvas");
  ctx = canvas.getContext("2d");

  // Set high DPI support
  const devicePixelRatio = window.devicePixelRatio || 1;
  const canvasWidth = canvas.width;
  const canvasHeight = canvas.height;

  canvas.width = canvasWidth * devicePixelRatio;
  canvas.height = canvasHeight * devicePixelRatio;
  canvas.style.width = canvasWidth + "px";
  canvas.style.height = canvasHeight + "px";

  ctx.scale(devicePixelRatio, devicePixelRatio);

  // Initial draw
  drawVisualization();
}

function initializeForm() {
  // Add event listeners for real-time updates
  ["wallWidth", "wallHeight", "resolution"].forEach((id) => {
    document.getElementById(id).addEventListener("input", drawVisualization);
  });
}

function addObstacle() {
  const container = document.getElementById("obstaclesContainer");
  const obstacleIndex = container.children.length;

  const obstacleDiv = document.createElement("div");
  obstacleDiv.className = "obstacle-item";
  obstacleDiv.innerHTML = `
        <div class="row">
            <input type="text" placeholder="Label" value="Obstacle ${
              obstacleIndex + 1
            }">
            <button type="button" class="btn btn-danger" onclick="removeObstacle(this)" style="width: auto; padding: 5px 10px;">×</button>
        </div>
        <div class="row">
            <input type="number" placeholder="X (m)" value="${
              2.5 + obstacleIndex * 0.5
            }" step="0.1" onchange="drawVisualization()">
            <input type="number" placeholder="Y (m)" value="${
              2.5 + obstacleIndex * 0.5
            }" step="0.1" onchange="drawVisualization()">
        </div>
        <div class="row">
            <input type="number" placeholder="Width (m)" value="0.5" step="0.1" min="0.1" onchange="drawVisualization()">
            <input type="number" placeholder="Height (m)" value="0.5" step="0.1" min="0.1" onchange="drawVisualization()">
        </div>
    `;

  container.appendChild(obstacleDiv);
  drawVisualization();
}

function removeObstacle(button) {
  const obstacleDiv = button.closest(".obstacle-item");
  obstacleDiv.remove();
  drawVisualization();
}

function getObstacles() {
  const obstacles = [];
  const obstacleItems = document.querySelectorAll(".obstacle-item");

  obstacleItems.forEach((item) => {
    const inputs = item.querySelectorAll("input");
    const label = inputs[0].value || "Obstacle";
    const x = parseFloat(inputs[1].value) || 0;
    const y = parseFloat(inputs[2].value) || 0;
    const width = parseFloat(inputs[3].value) || 0.1;
    const height = parseFloat(inputs[4].value) || 0.1;

    obstacles.push({ x, y, width, height, label });
  });

  return obstacles;
}

function calculateCanvasMapping(wallWidth, wallHeight) {
  const canvasWidth = canvas.width / (window.devicePixelRatio || 1);
  const canvasHeight = canvas.height / (window.devicePixelRatio || 1);

  const availableWidth = canvasWidth - 2 * CONFIG.CANVAS_PADDING;
  const availableHeight = canvasHeight - 2 * CONFIG.CANVAS_PADDING;

  const scaleX = availableWidth / wallWidth;
  const scaleY = availableHeight / wallHeight;

  canvasScale = Math.min(scaleX, scaleY);

  const scaledWidth = wallWidth * canvasScale;
  const scaledHeight = wallHeight * canvasScale;

  canvasOffsetX = (canvasWidth - scaledWidth) / 2;
  canvasOffsetY = (canvasHeight - scaledHeight) / 2;
}

function worldToCanvas(x, y) {
  return {
    x: canvasOffsetX + x * canvasScale,
    y: canvasOffsetY + y * canvasScale,
  };
}

function drawVisualization() {
  const wallWidth = parseFloat(document.getElementById("wallWidth").value) || 5;
  const wallHeight =
    parseFloat(document.getElementById("wallHeight").value) || 5;
  const resolution =
    parseFloat(document.getElementById("resolution").value) || 0.25;

  calculateCanvasMapping(wallWidth, wallHeight);

  // Clear canvas
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // Draw grid
  drawGrid(wallWidth, wallHeight, resolution);

  // Draw wall boundary
  drawWall(wallWidth, wallHeight);

  // Draw obstacles
  const obstacles = getObstacles();
  obstacles.forEach((obstacle) => drawObstacle(obstacle));

  // Draw trajectory if available
  if (currentWaypoints.length > 0) {
    drawTrajectory();

    // Draw robot position if playback is active
    if (playbackState.currentIndex < currentWaypoints.length) {
      drawRobot(currentWaypoints[playbackState.currentIndex]);
    }
  }
}

function drawGrid(wallWidth, wallHeight, resolution) {
  ctx.strokeStyle = CONFIG.GRID_COLOR;
  ctx.lineWidth = 1;

  // Vertical lines
  for (let x = 0; x <= wallWidth; x += resolution) {
    const canvasPos = worldToCanvas(x, 0);
    const endPos = worldToCanvas(x, wallHeight);

    ctx.beginPath();
    ctx.moveTo(canvasPos.x, canvasPos.y);
    ctx.lineTo(endPos.x, endPos.y);
    ctx.stroke();
  }

  // Horizontal lines
  for (let y = 0; y <= wallHeight; y += resolution) {
    const canvasPos = worldToCanvas(0, y);
    const endPos = worldToCanvas(wallWidth, y);

    ctx.beginPath();
    ctx.moveTo(canvasPos.x, canvasPos.y);
    ctx.lineTo(endPos.x, endPos.y);
    ctx.stroke();
  }
}

function drawWall(wallWidth, wallHeight) {
  const topLeft = worldToCanvas(0, 0);
  const bottomRight = worldToCanvas(wallWidth, wallHeight);

  ctx.strokeStyle = CONFIG.WALL_COLOR;
  ctx.lineWidth = 3;
  ctx.strokeRect(
    topLeft.x,
    topLeft.y,
    bottomRight.x - topLeft.x,
    bottomRight.y - topLeft.y
  );
}

function drawObstacle(obstacle) {
  const topLeft = worldToCanvas(
    obstacle.x - obstacle.width / 2,
    obstacle.y - obstacle.height / 2
  );
  const bottomRight = worldToCanvas(
    obstacle.x + obstacle.width / 2,
    obstacle.y + obstacle.height / 2
  );

  // Fill obstacle
  ctx.fillStyle = CONFIG.OBSTACLE_COLOR;
  ctx.fillRect(
    topLeft.x,
    topLeft.y,
    bottomRight.x - topLeft.x,
    bottomRight.y - topLeft.y
  );

  // Draw obstacle border
  ctx.strokeStyle = "#721c24";
  ctx.lineWidth = 2;
  ctx.strokeRect(
    topLeft.x,
    topLeft.y,
    bottomRight.x - topLeft.x,
    bottomRight.y - topLeft.y
  );

  // Draw label
  const center = worldToCanvas(obstacle.x, obstacle.y);
  ctx.fillStyle = "white";
  ctx.font = "12px Arial";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(obstacle.label, center.x, center.y);
}

function drawTrajectory() {
  if (currentWaypoints.length < 2) return;

  ctx.strokeStyle = CONFIG.PATH_COLOR;
  ctx.lineWidth = 2;
  ctx.setLineDash([]);

  ctx.beginPath();

  for (let i = 0; i < currentWaypoints.length; i++) {
    const wp = currentWaypoints[i];
    const canvasPos = worldToCanvas(wp.x, wp.y);

    if (i === 0) {
      ctx.moveTo(canvasPos.x, canvasPos.y);
    } else {
      ctx.lineTo(canvasPos.x, canvasPos.y);
    }
  }

  ctx.stroke();

  // Draw waypoints as small circles
  ctx.fillStyle = CONFIG.PATH_COLOR;
  currentWaypoints.forEach((wp) => {
    const canvasPos = worldToCanvas(wp.x, wp.y);
    ctx.beginPath();
    ctx.arc(canvasPos.x, canvasPos.y, 2, 0, 2 * Math.PI);
    ctx.fill();
  });
}

function drawRobot(waypoint) {
  const canvasPos = worldToCanvas(waypoint.x, waypoint.y);

  // Draw robot body
  ctx.fillStyle = CONFIG.ROBOT_COLOR;
  ctx.beginPath();
  ctx.arc(canvasPos.x, canvasPos.y, CONFIG.ROBOT_SIZE, 0, 2 * Math.PI);
  ctx.fill();

  // Draw robot direction indicator
  const directionLength = CONFIG.ROBOT_SIZE * 1.5;
  const endX = canvasPos.x + Math.cos(waypoint.theta) * directionLength;
  const endY = canvasPos.y + Math.sin(waypoint.theta) * directionLength;

  ctx.strokeStyle = "white";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(canvasPos.x, canvasPos.y);
  ctx.lineTo(endX, endY);
  ctx.stroke();
}

async function generatePlan() {
  const planData = {
    name: document.getElementById("planName").value || "Unnamed Plan",
    wall: {
      width: parseFloat(document.getElementById("wallWidth").value),
      height: parseFloat(document.getElementById("wallHeight").value),
    },
    obstacles: getObstacles(),
    planner: document.getElementById("planner").value,
    resolution: parseFloat(document.getElementById("resolution").value),
    notes: document.getElementById("notes").value,
  };

  showStatus("Generating coverage plan...", "info");
  showLoading(true);

  try {
    const response = await fetch(`${CONFIG.API_BASE_URL}/api/v1/plan`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(planData),
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || "Failed to generate plan");
    }

    const result = await response.json();
    showStatus(
      `Plan generated successfully! Trajectory ID: ${result.trajectory_id}`,
      "success"
    );

    // Load the generated plan details
    await loadPlanDetails(result.trajectory_id);
  } catch (error) {
    showStatus(`Error generating plan: ${error.message}`, "error");
    console.error("Generation error:", error);
  } finally {
    showLoading(false);
  }
}

async function loadPlanDetails(trajectoryId) {
  try {
    const response = await fetch(
      `${CONFIG.API_BASE_URL}/api/v1/plan/${trajectoryId}?include_waypoints=true&limit=1000`
    );

    if (!response.ok) {
      throw new Error("Failed to load plan details");
    }

    const planDetails = await response.json();
    currentPlan = planDetails;
    currentWaypoints = planDetails.waypoints || [];

    // Update UI
    updatePlanStats(planDetails);
    setupPlaybackControls();
    drawVisualization();

    showStatus(
      `Loaded plan "${planDetails.name}" with ${currentWaypoints.length} waypoints`,
      "success"
    );
  } catch (error) {
    showStatus(`Error loading plan details: ${error.message}`, "error");
    console.error("Load error:", error);
  }
}

async function loadExistingPlan() {
  const loadSection = document.getElementById("loadPlanSection");
  const plansList = document.getElementById("plansList");

  if (loadSection.style.display === "none") {
    // Show and populate plans list
    showLoading(true);

    try {
      const response = await fetch(
        `${CONFIG.API_BASE_URL}/api/v1/plan?limit=50`
      );

      if (!response.ok) {
        throw new Error("Failed to load plans list");
      }

      const data = await response.json();
      const plans = data.trajectories || [];

      plansList.innerHTML = "";

      if (plans.length === 0) {
        plansList.innerHTML = "<p>No plans found. Generate a plan first.</p>";
      } else {
        plans.forEach((plan) => {
          const planItem = document.createElement("div");
          planItem.className = "obstacle-item";
          planItem.innerHTML = `
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <strong>${plan.name}</strong><br>
                                <small>${plan.wall_width}×${
            plan.wall_height
          }m, ${plan.waypoint_count} waypoints</small><br>
                                <small>Created: ${new Date(
                                  plan.created_at
                                ).toLocaleDateString()}</small>
                            </div>
                            <button type="button" class="btn" onclick="loadPlanDetails(${
                              plan.id
                            })">Load</button>
                        </div>
                    `;
          plansList.appendChild(planItem);
        });
      }

      loadSection.style.display = "block";
    } catch (error) {
      showStatus(`Error loading plans: ${error.message}`, "error");
    } finally {
      showLoading(false);
    }
  } else {
    loadSection.style.display = "none";
  }
}

function updatePlanStats(plan) {
  document.getElementById("trajectoryId").textContent = plan.id;
  document.getElementById("totalWaypointsCount").textContent =
    plan.waypoint_count;

  const area = plan.wall_width * plan.wall_height;
  document.getElementById("coverageArea").textContent = area.toFixed(2);

  // Estimate time (assuming 0.5 m/s speed)
  const estimatedSeconds = (plan.waypoint_count * plan.resolution) / 0.5;
  const estimatedMinutes = (estimatedSeconds / 60).toFixed(1);
  document.getElementById("estimatedTime").textContent = estimatedMinutes;

  document.getElementById("planStats").style.display = "block";
}

function setupPlaybackControls() {
  if (currentWaypoints.length === 0) {
    document.getElementById("playbackControls").style.display = "none";
    return;
  }

  document.getElementById("playbackControls").style.display = "flex";
  document.getElementById("progressSlider").max = currentWaypoints.length - 1;
  document.getElementById("totalWaypoints").textContent =
    currentWaypoints.length;

  resetPlayback();
}

function playPause() {
  if (playbackState.isPlaying) {
    pausePlayback();
  } else {
    startPlayback();
  }
}

function startPlayback() {
  if (currentWaypoints.length === 0) return;

  playbackState.isPlaying = true;

  const baseInterval = 100; // Base interval in ms
  const interval = baseInterval / playbackState.speed;

  playbackState.intervalId = setInterval(() => {
    if (playbackState.currentIndex < currentWaypoints.length - 1) {
      playbackState.currentIndex++;
      updatePlaybackUI();
      drawVisualization();
    } else {
      pausePlayback();
    }
  }, interval);
}

function pausePlayback() {
  playbackState.isPlaying = false;

  if (playbackState.intervalId) {
    clearInterval(playbackState.intervalId);
    playbackState.intervalId = null;
  }
}

function stopPlayback() {
  pausePlayback();
  resetPlayback();
}

function resetPlayback() {
  playbackState.currentIndex = 0;
  updatePlaybackUI();
  drawVisualization();
}

function stepForward() {
  if (playbackState.currentIndex < currentWaypoints.length - 1) {
    playbackState.currentIndex++;
    updatePlaybackUI();
    drawVisualization();
  }
}

function stepBackward() {
  if (playbackState.currentIndex > 0) {
    playbackState.currentIndex--;
    updatePlaybackUI();
    drawVisualization();
  }
}

function seekToPosition(value) {
  playbackState.currentIndex = parseInt(value);
  updatePlaybackUI();
  drawVisualization();
}

function updatePlaybackSpeed(value) {
  playbackState.speed = parseFloat(value);
  document.getElementById("speedDisplay").textContent = `${value}x`;

  // Restart playback with new speed if currently playing
  if (playbackState.isPlaying) {
    pausePlayback();
    startPlayback();
  }
}

function updatePlaybackUI() {
  document.getElementById("progressSlider").value = playbackState.currentIndex;
  document.getElementById("playbackPosition").textContent =
    playbackState.currentIndex + 1;
}

function clearAll() {
  currentPlan = null;
  currentWaypoints = [];
  resetPlayback();

  document.getElementById("planStats").style.display = "none";
  document.getElementById("playbackControls").style.display = "none";
  document.getElementById("loadPlanSection").style.display = "none";

  // Clear obstacles
  document.getElementById("obstaclesContainer").innerHTML = "";
  addObstacle();

  drawVisualization();
  showStatus("Cleared all data", "info");
}

function showStatus(message, type = "info") {
  const statusMessages = document.getElementById("statusMessages");

  const alertClass =
    type === "error"
      ? "alert-error"
      : type === "success"
      ? "alert-success"
      : "alert-info";

  statusMessages.innerHTML = `<div class="alert ${alertClass}">${message}</div>`;

  // Auto-hide success and info messages after 5 seconds
  if (type !== "error") {
    setTimeout(() => {
      if (statusMessages.innerHTML.includes(message)) {
        statusMessages.innerHTML = "";
      }
    }, 5000);
  }
}

function showLoading(show) {
  const loadingElements = document.querySelectorAll(".loading");
  loadingElements.forEach((el) => {
    el.style.display = show ? "block" : "none";
  });
}

// Window resize handler
window.addEventListener("resize", function () {
  setTimeout(() => {
    initializeCanvas();
    drawVisualization();
  }, 100);
});
