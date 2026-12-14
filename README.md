# Task Manager - Microservices Application

A microservices-based task management application deployed using Jenkins CI/CD, Docker, Kubernetes, with Prometheus and Grafana monitoring.

## Architecture

The application consists of three interdependent microservices:

1. **Frontend Service** (Python Flask) - Web UI for task management
2. **API Service** (Python Flask) - REST API backend
3. **Worker Service** (Python) - Background task processor
4. **PostgreSQL** - Persistent database storage

## Tech Stack

- **CI/CD**: Jenkins
- **Containerization**: Docker
- **Orchestration**: Kubernetes (Minikube)
- **Monitoring**: Prometheus + Grafana
- **Testing**: pytest, Selenium WebDriver
- **Load Testing**: Locust / Custom scripts

## Project Structure

```
microservices-app/
├── frontend/           # Frontend web service
├── api-service/        # REST API service
├── worker-service/     # Background worker
├── k8s/               # Kubernetes manifests
├── monitoring/        # Prometheus & Grafana configs
├── tests/selenium/    # Functional tests
├── load-test/         # Load testing scripts
├── Jenkinsfile        # CI/CD pipeline
└── docker-compose.yml # Local development
```

## Quick Start

```bash
# Local development with Docker Compose
docker-compose up -d

# Access the application
# Frontend: http://localhost:5000
# API: http://localhost:5001
```

## Kubernetes Deployment

```bash
# Start Minikube
minikube start

# Deploy application
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/

# Deploy monitoring
kubectl apply -f monitoring/

# Access services
minikube service frontend -n taskmanager
```
