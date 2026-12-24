from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "SocialPilot API",
        "version": "1.0.0",
    }


def test_readiness_check_healthy() -> None:
    with (
        patch(
            "app.api.v1.endpoints.health.verify_database_connection",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.api.v1.endpoints.health.verify_redis_connection",
            new=AsyncMock(return_value=None),
        ),
    ):
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "services": {
            "postgresql": "connected",
            "redis": "connected",
        },
    }


def test_readiness_check_postgresql_unavailable() -> None:
    with (
        patch(
            "app.api.v1.endpoints.health.verify_database_connection",
            new=AsyncMock(side_effect=RuntimeError("connection refused")),
        ),
        patch(
            "app.api.v1.endpoints.health.verify_redis_connection",
            new=AsyncMock(return_value=None),
        ),
    ):
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "services": {
            "postgresql": "disconnected",
            "redis": "connected",
        },
    }


def test_readiness_check_redis_unavailable() -> None:
    with (
        patch(
            "app.api.v1.endpoints.health.verify_database_connection",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.api.v1.endpoints.health.verify_redis_connection",
            new=AsyncMock(side_effect=RuntimeError("redis unreachable")),
        ),
    ):
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "services": {
            "postgresql": "connected",
            "redis": "disconnected",
        },
    }
