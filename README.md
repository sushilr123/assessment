# Coverage Planning System

A full-stack web application for robotic coverage planning that generates optimal trajectory paths for robots to cover rectangular areas while avoiding obstacles.

## 🚀 Features

- **Coverage Planning Algorithm**: Lawnmower/Boustrophedon pattern with intelligent obstacle avoidance
- **REST API**: FastAPI backend with full CRUD operations and spatial queries
- **Database**: SQLite with R-Tree spatial indexing for efficient trajectory storage
- **Interactive Visualization**: HTML5 Canvas-based 2D trajectory visualization with playback controls
- **Comprehensive Testing**: 36 test cases covering all components with pytest
- **Request Timing**: Built-in middleware for performance monitoring

## 📋 System Requirements

- Python 3.11+
- SQLite 3.38+ (with R-Tree extension support)
- Modern web browser (Chrome, Firefox, Safari, Edge)

## 🛠️ Installation & Setup

### 1. Clone and Navigate

```bash
git clone <repository-url>
cd assessment
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Start the Server

```bash
cd backend
python run_server.py
```

The server will start at `http://127.0.0.1:8000`

### 4. Access the Application

- **Web Interface**: http://127.0.0.1:8000
- **API Documentation**: http://127.0.0.1:8000/docs
- **Health Check**: http://127.0.0.1:8000/health

## 📁 Project Structure

```
assessment/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI application entry point
│   │   ├── routes.py        # API endpoint definitions
│   │   ├── models.py        # Pydantic request/response models
│   │   ├── database.py      # SQLAlchemy models and DB config
│   │   ├── db_helpers.py    # Database CRUD operations
│   │   └── planner.py       # Coverage planning algorithm
│   ├── run_server.py        # Server startup script
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── index.html          # Main web interface
│   ├── app.js              # JavaScript application logic
│   └── style.css           # UI styling
├── tests/
│   ├── conftest.py         # Pytest configuration and fixtures
│   ├── test_api.py         # API endpoint tests
│   ├── test_database.py    # Database operation tests
│   └── test_planner.py     # Coverage algorithm tests
└── README.md               # This file
```

## 🔧 API Endpoints

### Core Operations

- `POST /api/v1/plan` - Create new trajectory plan
- `GET /api/v1/plan/{id}` - Retrieve specific plan
- `GET /api/v1/plan` - List all plans with filtering
- `DELETE /api/v1/plan/{id}` - Delete plan

### System

- `GET /health` - Health check
- `GET /metrics` - Performance metrics
- `GET /api/v1/stats` - Database statistics

### Request Example

```json
{
  "name": "Living Room Coverage",
  "wall": { "width": 10.0, "height": 8.0 },
  "obstacles": [
    { "x": 3.0, "y": 2.0, "width": 1.5, "height": 1.0, "label": "Table" },
    { "x": 7.0, "y": 5.0, "width": 1.0, "height": 2.0, "label": "Couch" }
  ],
  "planner": "lawnmower",
  "resolution": 0.5,
  "notes": "Living room cleaning pattern"
}
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test categories
python -m pytest tests/test_api.py -v      # API tests
python -m pytest tests/test_database.py -v # Database tests
python -m pytest tests/test_planner.py -v  # Algorithm tests
```

**Test Coverage**: 36 tests covering:

- ✅ API endpoints and error handling
- ✅ Database operations and relationships
- ✅ Coverage planning algorithms
- ✅ Obstacle avoidance validation

## 🤖 Coverage Planning Algorithm

The system implements a **Lawnmower (Boustrophedon) pattern** algorithm:

1. **Grid Generation**: Creates a regular grid based on specified resolution
2. **Obstacle Detection**: Validates each point against rectangular obstacles
3. **Path Optimization**: Generates back-and-forth coverage pattern
4. **Boundary Handling**: Ensures complete coverage within wall boundaries

### Algorithm Features

- Configurable resolution (0.1m to 1.0m spacing)
- Efficient obstacle avoidance
- Theta (heading) calculation for robot orientation
- Temporal sequencing for trajectory playback

## 🎮 Web Interface Usage

1. **Create Plan**: Fill in wall dimensions and obstacle parameters
2. **Add Obstacles**: Define rectangular obstacles with position and size
3. **Generate Trajectory**: Click "Generate Plan" to create coverage path
4. **Visualize**: View interactive 2D visualization with obstacles and trajectory
5. **Playback**: Use controls to animate robot movement along the path
6. **Manage Plans**: Save, retrieve, and delete trajectory plans

### Visualization Features

- Real-time trajectory rendering
- Obstacle visualization with labels
- Playback controls (play/pause/speed)
- Zoom and pan capabilities
- Waypoint information display

## 📊 Database Schema

### Tables

- **trajectory_meta**: Plan metadata (wall size, resolution, planner type)
- **waypoint**: Individual trajectory points (x, y, theta, time)
- **obstacle**: Rectangular obstacles (position, dimensions, labels)

### Indexing

- R-Tree spatial indexing for efficient spatial queries
- Foreign key constraints for data integrity
- Cascade deletes for related data cleanup

## 🔍 Performance Monitoring

The system includes built-in performance monitoring:

- Request timing middleware
- Metrics endpoint for monitoring
- Database query optimization
- Spatial indexing for large datasets

## 🐛 Troubleshooting

### Common Issues

1. **SQLite R-Tree Extension Missing**

   ```
   Solution: Install SQLite with R-Tree support or use regular indexing fallback
   ```

2. **Port 8000 Already in Use**

   ```bash
   # Find and kill process using port 8000
   netstat -ano | findstr :8000
   taskkill /PID <process_id> /F
   ```

3. **Database Lock Issues**
   ```
   Solution: Ensure all database connections are properly closed
   ```

### Debug Mode

Enable debug logging by setting environment variable:

```bash
export LOG_LEVEL=DEBUG
```

## 🚀 Production Deployment

### Docker Deployment (Recommended)

```bash
# Build image
docker build -t coverage-planner .

# Run container
docker run -p 8000:8000 coverage-planner
```

### Environment Configuration

- Set `DATABASE_URL` for production database
- Configure `CORS_ORIGINS` for frontend domains
- Set appropriate log levels for production

## 🤝 Contributing

### Development Setup

1. Fork the repository
2. Create feature branch: `git checkout -b feature/new-feature`
3. Run tests: `python -m pytest tests/ -v`
4. Submit pull request

### Code Standards

- Follow PEP 8 for Python code
- Add tests for new features
- Update documentation for API changes
- Use type hints for new functions

## 📝 License

MIT License - see LICENSE file for details

## 👥 Team

- **Backend Development**: FastAPI, SQLAlchemy, Coverage Algorithms
- **Frontend Development**: HTML5 Canvas, JavaScript, UI/UX
- **Testing & QA**: Pytest, Test Coverage, Integration Testing
- **DevOps**: Deployment, Monitoring, Performance Optimization

---

**Built with**: Python 3.11, FastAPI, SQLAlchemy, SQLite, HTML5 Canvas, Pytest
