"""Tests for API endpoints (mocked — no API calls)."""

from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from structx.api import app


@pytest.fixture
def client():
    return TestClient(app)


class TestHealthEndpoint:
    def test_health(self, client):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "invoice" in data["schemas"]


class TestSchemasEndpoint:
    def test_list_schemas(self, client):
        response = client.get("/api/v1/schemas")
        assert response.status_code == 200
        schemas = response.json()
        names = [s["name"] for s in schemas]
        assert "invoice" in names
        assert "contact" in names
        assert "article" in names


class TestExtractEndpoint:
    def test_missing_schema(self, client):
        response = client.post("/api/v1/extract", json={
            "content": "Some document text",
        })
        assert response.status_code == 400

    def test_unknown_schema(self, client):
        response = client.post("/api/v1/extract", json={
            "content": "Some text",
            "schema_name": "nonexistent",
        })
        assert response.status_code == 400

    def test_empty_document(self, client):
        response = client.post("/api/v1/extract", json={
            "content": "   ",
            "schema_name": "contact",
        })
        assert response.status_code == 400

    @patch("structx.api._extractor")
    def test_successful_extraction(self, mock_extractor, client):
        from structx.schemas.validator import ValidationResult
        from structx.extractors.llm_extractor import ExtractionResult

        mock_extractor.extract = AsyncMock(return_value=ExtractionResult(
            data={"name": "Alice", "email": "alice@example.com"},
            validation=ValidationResult(valid=True, confidence=1.0),
            raw_response='{"name": "Alice"}',
            retries=0,
            model="test",
        ))

        response = client.post("/api/v1/extract", json={
            "content": "Alice can be reached at alice@example.com",
            "schema_name": "contact",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["data"]["name"] == "Alice"
