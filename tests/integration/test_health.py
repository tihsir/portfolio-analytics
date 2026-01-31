"""
Integration tests for health check endpoint.
"""

import pytest
from fastapi import status


class TestHealthEndpoint:
    """Test suite for health check endpoint."""
    
    def test_health_check(self, client):
        """Test health check returns OK."""
        response = client.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "ok"
        assert "version" in data
    
    def test_docs_available(self, client):
        """Test OpenAPI docs are available."""
        response = client.get("/docs")
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_openapi_schema_available(self, client):
        """Test OpenAPI schema is available."""
        response = client.get("/openapi.json")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "openapi" in data
        assert "paths" in data
