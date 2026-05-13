"""
Feature Suggester Module
Analyzes code patterns, intent, and tech stack to suggest
3-5 high-value feature additions with code scaffolding.
"""

import re
import os
from typing import List, Dict, Any


def detect_project_type(files: Dict[str, str]) -> Dict[str, Any]:
    """Detect project type and tech stack from file contents"""
    project_info = {
        "type": "general",
        "frameworks": [],
        "has_db": False,
        "has_api": False,
        "has_auth": False,
        "has_tests": False,
        "has_logging": False,
        "has_cache": False,
        "languages": set(),
        "patterns": []
    }

    all_code = '\n'.join(files.values()).lower()

    # Framework detection
    framework_patterns = [
        (r'from flask import|import flask', 'Flask'),
        (r'from django|import django|django\.', 'Django'),
        (r'from fastapi|import fastapi', 'FastAPI'),
        (r'express\s*=\s*require|from express', 'Express.js'),
        (r'import react|from react', 'React'),
        (r'import vue|from vue', 'Vue.js'),
        (r'import angular|from @angular', 'Angular'),
        (r'spring boot|@springbootapplication', 'Spring Boot'),
        (r'import tensorflow|import torch|import keras', 'ML/AI Framework'),
        (r'import pandas|import numpy', 'Data Science Stack'),
        (r'import sqlalchemy|from sqlalchemy', 'SQLAlchemy ORM'),
        (r'import redis|from redis', 'Redis'),
        (r'import celery|from celery', 'Celery (Task Queue)'),
    ]

    for pattern, name in framework_patterns:
        if re.search(pattern, all_code):
            project_info["frameworks"].append(name)

    # Capability detection
    project_info["has_db"] = bool(re.search(r'database|sqlite|postgres|mysql|mongodb|cursor\.execute', all_code))
    project_info["has_api"] = bool(re.search(r'@app\.route|@router\.|fetch\(|requests\.get|axios', all_code))
    project_info["has_auth"] = bool(re.search(r'login|logout|authenticate|jwt|session|password', all_code))
    project_info["has_tests"] = bool(re.search(r'import unittest|import pytest|describe\(|test\(|@test', all_code))
    project_info["has_logging"] = bool(re.search(r'import logging|console\.log|log4j|winston', all_code))
    project_info["has_cache"] = bool(re.search(r'cache|redis|memcache|lru_cache', all_code))

    # Project type classification
    if 'Flask' in project_info["frameworks"] or 'FastAPI' in project_info["frameworks"] or 'Django' in project_info["frameworks"]:
        project_info["type"] = "web_backend"
    elif 'React' in project_info["frameworks"] or 'Vue.js' in project_info["frameworks"]:
        project_info["type"] = "web_frontend"
    elif 'ML/AI Framework' in project_info["frameworks"] or 'Data Science Stack' in project_info["frameworks"]:
        project_info["type"] = "ml_data_science"
    elif project_info["has_db"] and project_info["has_api"]:
        project_info["type"] = "api_service"

    return project_info


FEATURE_TEMPLATES = {
    "web_backend": [
        {
            "title": "🔐 JWT Authentication Middleware",
            "priority": "HIGH",
            "effort": "2-4 hours",
            "impact": "Security + User Management",
            "description": "Add stateless JWT-based authentication for all protected routes",
            "rationale": "No authentication system detected - critical for production security",
            "code_scaffold": '''# Install: pip install PyJWT
import jwt
import os
from functools import wraps
from flask import request, jsonify

SECRET_KEY = os.environ.get("JWT_SECRET", "change-me-in-production")

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            return jsonify({"error": "Token missing"}), 401
        try:
            data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            request.user = data
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
        return f(*args, **kwargs)
    return decorated

# Usage:
@app.route("/api/protected")
@token_required
def protected_route():
    return jsonify({"user": request.user})''',
            "benefits": ["Industry-standard auth", "Stateless (scales horizontally)", "Works with mobile apps"]
        },
        {
            "title": "🚦 Rate Limiting & API Throttling",
            "priority": "HIGH",
            "effort": "1-2 hours",
            "impact": "Security + Performance",
            "description": "Prevent API abuse with per-IP and per-user rate limiting",
            "rationale": "Without rate limiting, your API is vulnerable to DDoS and brute force attacks",
            "code_scaffold": '''# Install: pip install flask-limiter
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

@app.route("/api/login", methods=["POST"])
@limiter.limit("5 per minute")  # Strict limit on auth endpoints
def login():
    pass

@app.route("/api/search")
@limiter.limit("30 per minute")
def search():
    pass''',
            "benefits": ["DDoS protection", "Prevents brute force", "Fair usage enforcement"]
        },
        {
            "title": "📊 Request Logging & Metrics",
            "priority": "MEDIUM",
            "effort": "2-3 hours",
            "impact": "Observability + Debugging",
            "description": "Structured JSON logging with request/response metrics and error tracking",
            "rationale": "No logging infrastructure detected - impossible to debug production issues",
            "code_scaffold": '''import logging
import time
import json
from flask import request, g

logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'
)
logger = logging.getLogger(__name__)

@app.before_request
def start_timer():
    g.start_time = time.time()

@app.after_request
def log_request(response):
    duration_ms = (time.time() - g.start_time) * 1000
    log_data = {
        "method": request.method,
        "path": request.path,
        "status": response.status_code,
        "duration_ms": round(duration_ms, 2),
        "ip": request.remote_addr,
    }
    logger.info(json.dumps(log_data))
    return response''',
            "benefits": ["Debug production issues", "Performance monitoring", "Audit trail"]
        },
        {
            "title": "⚡ Redis Caching Layer",
            "priority": "MEDIUM",
            "effort": "3-5 hours",
            "impact": "Performance (10-100x speedup)",
            "description": "Cache expensive database queries and computed results",
            "rationale": "No caching detected - repeated expensive operations waste resources",
            "code_scaffold": '''# Install: pip install redis
import redis
import json
import functools

redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)

def cache(ttl_seconds=300):
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            key = f"{f.__name__}:{args}:{kwargs}"
            cached = redis_client.get(key)
            if cached:
                return json.loads(cached)
            result = f(*args, **kwargs)
            redis_client.setex(key, ttl_seconds, json.dumps(result))
            return result
        return wrapper
    return decorator

@cache(ttl_seconds=60)
def get_user_data(user_id: int):
    # This expensive DB call is now cached for 60 seconds
    return db.query(User).filter_by(id=user_id).first()''',
            "benefits": ["10-100x faster repeated queries", "Reduced DB load", "Better scalability"]
        },
        {
            "title": "🧪 Automated Test Suite",
            "priority": "HIGH",
            "effort": "4-8 hours",
            "impact": "Code Quality + Reliability",
            "description": "Unit and integration tests with coverage reporting",
            "rationale": "No test files detected - changes risk silent regressions",
            "code_scaffold": '''# Install: pip install pytest pytest-cov
# Run: pytest --cov=. --cov-report=html

import pytest
from app import app, db

@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["DATABASE_URL"] = "sqlite:///:memory:"
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200

def test_auth_required(client):
    response = client.get("/api/protected")
    assert response.status_code == 401

def test_login_rate_limit(client):
    for _ in range(6):
        response = client.post("/api/login", json={"user": "test"})
    assert response.status_code == 429  # Too Many Requests''',
            "benefits": ["Catch bugs before production", "Enables refactoring", "CI/CD ready"]
        }
    ],
    "ml_data_science": [
        {
            "title": "📉 MLflow Experiment Tracking",
            "priority": "HIGH",
            "effort": "2-4 hours",
            "impact": "Reproducibility + Team Collaboration",
            "description": "Track all experiments, hyperparameters, and model metrics automatically",
            "rationale": "No experiment tracking detected - impossible to reproduce results",
            "code_scaffold": '''# Install: pip install mlflow
import mlflow
import mlflow.sklearn

with mlflow.start_run(run_name="experiment_v1"):
    # Log hyperparameters
    mlflow.log_params({
        "learning_rate": 0.01,
        "n_estimators": 100,
        "max_depth": 5
    })
    
    # Train your model
    model.fit(X_train, y_train)
    
    # Log metrics
    mlflow.log_metrics({
        "accuracy": accuracy_score(y_test, predictions),
        "f1_score": f1_score(y_test, predictions, average="weighted")
    })
    
    # Save model
    mlflow.sklearn.log_model(model, "model")

# View UI: mlflow ui --port 5000''',
            "benefits": ["Reproducible experiments", "Compare runs visually", "Model registry"]
        },
        {
            "title": "🔄 Data Validation Pipeline",
            "priority": "HIGH",
            "effort": "2-3 hours",
            "impact": "Data Quality + Reliability",
            "description": "Validate incoming data against expected schema before processing",
            "rationale": "Bad data causes silent model degradation and crashes",
            "code_scaffold": '''# Install: pip install great-expectations
import great_expectations as ge
import pandas as pd

def validate_data(df: pd.DataFrame) -> bool:
    ge_df = ge.from_pandas(df)
    
    results = ge_df.expect_column_values_to_not_be_null("user_id")
    results = ge_df.expect_column_values_to_be_between(
        "age", min_value=0, max_value=150
    )
    results = ge_df.expect_column_values_to_be_in_set(
        "status", ["active", "inactive", "pending"]
    )
    
    validation_result = ge_df.validate()
    if not validation_result.success:
        raise ValueError(f"Data validation failed: {validation_result}")
    
    return True''',
            "benefits": ["Catch bad data early", "Automated quality checks", "Data drift detection"]
        },
        {
            "title": "🌐 Model Serving API",
            "priority": "MEDIUM",
            "effort": "3-5 hours",
            "impact": "Deployment + Accessibility",
            "description": "Deploy model as a REST API with batch prediction support",
            "rationale": "Models in notebooks can't serve production traffic",
            "code_scaffold": '''# Install: pip install fastapi uvicorn joblib
from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import numpy as np

app = FastAPI(title="ML Model API")
model = joblib.load("model.pkl")

class PredictionRequest(BaseModel):
    features: list[float]
    
class BatchRequest(BaseModel):
    instances: list[list[float]]

@app.post("/predict")
async def predict(request: PredictionRequest):
    prediction = model.predict([request.features])
    probability = model.predict_proba([request.features])
    return {
        "prediction": int(prediction[0]),
        "confidence": float(probability[0].max())
    }

@app.post("/predict/batch")
async def batch_predict(request: BatchRequest):
    predictions = model.predict(request.instances)
    return {"predictions": predictions.tolist()}
    
# Run: uvicorn app:app --reload''',
            "benefits": ["Scalable serving", "Batch predictions", "Auto-generated docs"]
        },
    ],
    "general": [
        {
            "title": "📝 Structured Logging System",
            "priority": "HIGH",
            "effort": "1-2 hours",
            "impact": "Observability + Debugging",
            "description": "Implement structured JSON logging with severity levels",
            "rationale": "Consistent logging makes debugging and monitoring possible",
            "code_scaffold": '''import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno
        })

def setup_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)
    return logger

logger = setup_logger(__name__)
logger.info("Application started", extra={"version": "1.0.0"})''',
            "benefits": ["Searchable logs", "Log aggregation ready", "Structured debugging"]
        },
        {
            "title": "⚙️ Configuration Management",
            "priority": "HIGH",
            "effort": "1-2 hours",
            "impact": "Security + Portability",
            "description": "Centralized config with environment-aware settings and validation",
            "rationale": "Hardcoded config values limit deployment flexibility and leak secrets",
            "code_scaffold": '''# Install: pip install pydantic-settings python-dotenv
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # App
    app_name: str = "My App"
    debug: bool = False
    
    # Database
    database_url: str
    db_pool_size: int = 5
    
    # Security
    secret_key: str
    jwt_expire_minutes: int = 30
    
    # External Services
    redis_url: str = "redis://localhost:6379"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

# Usage:
settings = get_settings()
print(settings.database_url)''',
            "benefits": ["12-factor app ready", "Type-safe config", "Environment separation"]
        },
        {
            "title": "🏥 Health Check Endpoints",
            "priority": "MEDIUM",
            "effort": "1 hour",
            "impact": "Reliability + Operations",
            "description": "Liveness and readiness checks for container/cloud deployment",
            "rationale": "Without health checks, load balancers route traffic to broken instances",
            "code_scaffold": '''import time
import psutil
from datetime import datetime

START_TIME = time.time()

def check_system_health() -> dict:
    return {
        "status": "healthy",
        "uptime_seconds": round(time.time() - START_TIME),
        "timestamp": datetime.utcnow().isoformat(),
        "system": {
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage("/").percent
        }
    }

def check_database_health(db) -> dict:
    try:
        db.execute("SELECT 1")
        return {"status": "connected", "latency_ms": 0}
    except Exception as e:
        return {"status": "error", "error": str(e)}

# Full health check
def full_health_check():
    return {
        "application": check_system_health(),
        "database": check_database_health(db),
        "cache": {"status": "connected"}
    }''',
            "benefits": ["K8s/Docker ready", "Auto-healing", "Monitoring integration"]
        },
    ]
}


def suggest_features(files: Dict[str, str]) -> List[Dict[str, Any]]:
    """Generate tailored feature suggestions based on project analysis"""
    project_info = detect_project_type(files)
    project_type = project_info["type"]

    # Get relevant templates
    suggestions = FEATURE_TEMPLATES.get(project_type, FEATURE_TEMPLATES["general"])

    # Filter out features that already exist
    filtered = []
    for suggestion in suggestions:
        title_lower = suggestion["title"].lower()
        if "auth" in title_lower and project_info["has_auth"]:
            continue
        if "log" in title_lower and project_info["has_logging"]:
            continue
        if "cache" in title_lower and project_info["has_cache"]:
            continue
        if "test" in title_lower and project_info["has_tests"]:
            continue
        filtered.append(suggestion)

    # Add general suggestions if we have fewer than 3
    if len(filtered) < 3:
        for sug in FEATURE_TEMPLATES["general"]:
            if sug not in filtered:
                filtered.append(sug)
            if len(filtered) >= 5:
                break

    return filtered[:5]  # Return top 5
