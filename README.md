# CodeCollab - Distributed Code Review Platform

A microservices-based code review system demonstrating production-grade distributed systems architecture with FastAPI, Docker, RabbitMQ, Redis, and PostgreSQL.

> 🎯 **Built to understand how companies like GitHub, GitLab, and Google build code review systems at scale**

## 🏗️ Architecture
```
┌─────────────────────────────────────────────────────────┐
│              API Gateway (NGINX) - Coming Soon          │
└────────────────────┬────────────────────────────────────┘
                     │
     ┌───────────────┼───────────────┬─────────────────┐
     ▼               ▼               ▼                 ▼
┌──────────┐   ┌──────────┐   ┌───────────┐   ┌──────────┐
│   User   │   │   Code   │   │  Review   │   │WebSocket │
│ Service  │   │ Service  │   │  Service  │   │ Service  │
│  :8001   │   │  :8002   │   │   :8003   │   │ (Future) │
└─────┬────┘   └─────┬────┘   └─────┬─────┘   └────┬─────┘
      │              │              │               │
      └──────────────┴──────────────┴───────────────┘
                     │
         ┌───────────┼───────────┬────────────┐
         ▼           ▼           ▼            ▼
    PostgreSQL    Redis    RabbitMQ    Docker Network
     Database     Cache    Msg Queue   
```

## ✨ Features

### Current Implementation
- ✅ **User Authentication:** JWT-based stateless auth with bcrypt password hashing
- ✅ **Code Submission:** Upload code with automatic GitHub-style diff generation
- ✅ **Code Review:** Add comments, line-specific feedback, threaded discussions
- ✅ **Approval Workflow:** Approve/reject submissions with status tracking
- ✅ **Async Messaging:** RabbitMQ for background notifications and analysis
- ✅ **Microservices:** 3 independent services with isolated databases
- ✅ **Containerized:** Full Docker Compose orchestration

### Coming Soon
- ⏳ WebSocket service for real-time collaboration
- ⏳ Analysis service for automated code quality checks
- ⏳ Notification service for email/Slack alerts
- ⏳ NGINX API Gateway with rate limiting
- ⏳ Redis caching layer for performance optimization

## 🛠️ Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Backend** | Python 3.12, FastAPI | High-performance async API framework |
| **Database** | PostgreSQL 15 | Reliable relational data storage |
| **Cache** | Redis 7 | Fast in-memory caching (ready for implementation) |
| **Message Queue** | RabbitMQ 3 | Asynchronous inter-service communication |
| **Containerization** | Docker, Docker Compose | Consistent development and deployment |
| **Authentication** | JWT (python-jose) | Stateless token-based auth |
| **Password Security** | bcrypt (passlib) | Secure password hashing |

## 🚀 Quick Start

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed
- Git

### Installation & Setup

1. **Clone the repository:**
```bash
git clone https://github.com/HappyPanchal22/CodeCollab.git
cd CodeCollab
```

2. **Start all services:**
```bash
docker-compose up --build
```

Wait for all services to start (takes ~30 seconds on first build).

3. **Access the services:**

| Service | URL | Description |
|---------|-----|-------------|
| User Service API | http://localhost:8001/docs | Authentication endpoints |
| Code Service API | http://localhost:8002/docs | Code submission endpoints |
| Review Service API | http://localhost:8003/docs | Review & approval endpoints |
| RabbitMQ Dashboard | http://localhost:15672 | Message queue monitoring (login: `codecollab`/`codecollab123`) |

## 📖 API Usage Examples

### 1. Register a User
```bash
POST http://localhost:8001/auth/register
Content-Type: application/json

{
  "username": "alice",
  "email": "alice@example.com",
  "password": "securepass123"
}
```

**Response:**
```json
{
  "id": 1,
  "username": "alice",
  "email": "alice@example.com",
  "created_at": "2026-02-05T12:00:00Z"
}
```

### 2. Login
```bash
POST http://localhost:8001/auth/login
Content-Type: application/json

{
  "username": "alice",
  "password": "securepass123"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 3. Submit Code for Review
```bash
POST http://localhost:8002/submissions
X-User-ID: 1
Content-Type: application/json

{
  "title": "Fix authentication bug",
  "description": "Updated JWT token validation logic",
  "original_code": "def login():\n    return True",
  "modified_code": "def login():\n    if validate_token():\n        return True\n    return False",
  "language": "python"
}
```

### 4. Get Code Diff (Like git diff)
```bash
GET http://localhost:8002/submissions/1/diff
```

**Response:**
```json
{
  "submission_id": 1,
  "diff": "--- original\n+++ modified\n@@ -1,1 +1,4 @@\n def login():\n-    return True\n+    if validate_token():\n+        return True\n+    return False",
  "additions": 3,
  "deletions": 1
}
```

### 5. Add Review Comment
```bash
POST http://localhost:8003/reviews
X-User-ID: 2
Content-Type: application/json

{
  "submission_id": 1,
  "comment": "Excellent security fix! Please add error handling for edge cases.",
  "line_number": 3,
  "type": "comment"
}
```

### 6. Approve Submission
```bash
POST http://localhost:8003/submissions/1/approve
X-User-ID: 2
Content-Type: application/json

{
  "comment": "All checks passed. Approved for production!"
}
```

## 🏛️ Project Structure
```
CodeCollab/
├── user-service/           # Authentication & user management
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py            # FastAPI app with auth endpoints
│   ├── models.py          # SQLAlchemy User model
│   ├── schemas.py         # Pydantic validation schemas
│   ├── auth.py            # JWT & password hashing logic
│   └── database.py        # Database connection
│
├── code-service/          # Code submission management
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py           # Submission CRUD & diff endpoints
│   ├── models.py         # SQLAlchemy Submission model
│   ├── schemas.py        # Pydantic schemas
│   └── database.py       # Database connection
│
├── review-service/       # Review & approval system
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py          # Review CRUD & approval endpoints
│   ├── models.py        # SQLAlchemy Review model
│   ├── schemas.py       # Pydantic schemas
│   └── database.py      # Database connection
│
├── docker-compose.yml   # Multi-container orchestration
├── .gitignore          # Git ignore rules
└── README.md           # This file
```

## 🎓 Key Learning Outcomes

### Microservices Concepts
- Service decomposition by business domain
- Independent deployment and scaling
- Database per service pattern
- API gateway pattern (planned)

### Distributed Systems
- Synchronous communication (REST APIs)
- Asynchronous messaging (RabbitMQ)
- Event-driven architecture
- Fault isolation and resilience

### Backend Development
- RESTful API design principles
- Authentication with JWT tokens
- Password security with bcrypt
- Database schema design with relationships

### DevOps & Infrastructure
- Docker containerization
- Multi-container orchestration
- Service networking
- Environment configuration

## 🔧 Development

### Running Individual Services
```bash
# Run only databases
docker-compose up postgres redis rabbitmq

# Run specific service
docker-compose up user-service

# View logs
docker-compose logs -f code-service

# Stop all services
docker-compose down
```

### Database Access
```bash
# Connect to PostgreSQL
docker exec -it codecollab-postgres psql -U codecollab -d codecollab_db

# View tables
\dt

# Query users
SELECT * FROM users;
```

### RabbitMQ Queue Monitoring

Access the management UI at http://localhost:15672
- Username: `codecollab`
- Password: `codecollab123`

View queues:
- `notifications` - Pending notification messages
- `analysis` - Code analysis tasks

## 🎯 Design Decisions

### Why Microservices?
- **Independent Scaling:** Scale Review Service during peak hours without touching User Service
- **Fault Isolation:** If Analysis Service crashes, users can still submit and review code
- **Technology Flexibility:** Each service can use optimal tools (e.g., different databases)
- **Team Autonomy:** Different teams can own different services in production

### Why RabbitMQ?
- **Async Processing:** Don't block user requests waiting for emails or analysis
- **Reliability:** Messages persist even if consumers are temporarily down
- **Decoupling:** Notification Service can restart without affecting Code Service

### Why Docker?
- **Consistency:** Runs identically on any machine (Windows, Mac, Linux, Cloud)
- **Isolation:** Each service has exact dependencies needed, no conflicts
- **Easy Deployment:** One command starts entire system

### Why PostgreSQL?
- **ACID Guarantees:** Critical for code review approval workflow
- **Relational Data:** Foreign keys maintain referential integrity
- **Rich Querying:** Complex joins for submission + reviews + users

## 🚧 Known Limitations & Future Improvements

### Current Limitations
- No authentication on inter-service calls (trust-based)
- Single database instance (potential bottleneck)
- No distributed tracing (hard to debug cross-service issues)
- Basic error handling (no circuit breakers)

### Planned Improvements
- **Service Mesh (Istio):** mTLS between services, automatic retries
- **API Gateway:** Centralized authentication, rate limiting
- **Caching Layer:** Redis for frequently-accessed data
- **Monitoring:** Prometheus + Grafana for metrics
- **CI/CD:** GitHub Actions for automated testing and deployment

## 📊 Performance Characteristics

| Operation | Latency | Notes |
|-----------|---------|-------|
| User Registration | ~50ms | Includes bcrypt hashing |
| User Login | ~30ms | JWT generation |
| Submit Code | ~60ms | Includes RabbitMQ publish |
| Get Submission | ~20ms | Database query |
| Calculate Diff | ~15ms | In-memory diff algorithm |
| Add Review | ~40ms | Database write + RabbitMQ |
| Approve Submission | ~80ms | Inter-service REST call |

*Measured on local Docker environment*

## 🤝 Contributing

This is a learning project, but contributions are welcome! Feel free to:
- Report bugs
- Suggest features
- Submit pull requests

## 📞 Contact

**Bhumi Panchal**
- 💼 LinkedIn: [https://www.linkedin.com/in/bhumi-panchal-58a28a24b/](https://www.linkedin.com/in/bhumi-panchal-58a28a24b/)
- 🎓 M.S. in Artificial Intelligence - Northeastern University

---

⭐ **Star this repo if you found it helpful!**

*Built in February 2026 as a hands-on learning project for understanding microservices architecture and distributed systems*