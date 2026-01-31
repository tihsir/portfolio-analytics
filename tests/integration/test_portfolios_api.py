"""
Integration tests for portfolio management endpoints.

Tests the full request/response cycle for portfolio CRUD operations.
"""

import pytest
from fastapi import status


class TestPortfolioEndpoints:
    """Test suite for /api/v1/portfolios endpoints."""
    
    def test_create_portfolio(self, client):
        """Test creating a new portfolio."""
        response = client.post(
            "/api/v1/portfolios/",
            json={"name": "My Portfolio", "description": "Test portfolio"}
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "My Portfolio"
        assert data["description"] == "Test portfolio"
        assert "id" in data
    
    def test_create_portfolio_without_description(self, client):
        """Test creating portfolio without description."""
        response = client.post(
            "/api/v1/portfolios/",
            json={"name": "Simple Portfolio"}
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Simple Portfolio"
        assert data["description"] is None
    
    def test_create_portfolio_empty_name_fails(self, client):
        """Empty name should be rejected."""
        response = client.post(
            "/api/v1/portfolios/",
            json={"name": ""}
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_list_portfolios(self, client):
        """Test listing all portfolios."""
        # Create a few portfolios
        client.post("/api/v1/portfolios/", json={"name": "Portfolio 1"})
        client.post("/api/v1/portfolios/", json={"name": "Portfolio 2"})
        
        response = client.get("/api/v1/portfolios/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) >= 2
    
    def test_get_portfolio_by_id(self, client, sample_portfolio):
        """Test getting portfolio by ID."""
        response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == sample_portfolio.id
        assert data["name"] == sample_portfolio.name
        assert "positions" in data
        assert len(data["positions"]) > 0
    
    def test_get_portfolio_not_found(self, client):
        """Test getting non-existent portfolio."""
        response = client.get("/api/v1/portfolios/99999")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_delete_portfolio(self, client):
        """Test deleting a portfolio."""
        # Create a portfolio
        create_response = client.post(
            "/api/v1/portfolios/",
            json={"name": "To Delete"}
        )
        portfolio_id = create_response.json()["id"]
        
        # Delete it
        delete_response = client.delete(f"/api/v1/portfolios/{portfolio_id}")
        assert delete_response.status_code == status.HTTP_204_NO_CONTENT
        
        # Verify it's gone
        get_response = client.get(f"/api/v1/portfolios/{portfolio_id}")
        assert get_response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_delete_portfolio_not_found(self, client):
        """Test deleting non-existent portfolio."""
        response = client.delete("/api/v1/portfolios/99999")
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestPositionEndpoints:
    """Test suite for position management within portfolios."""
    
    def test_add_position(self, client, sample_assets):
        """Test adding a position to a portfolio."""
        # Create portfolio
        portfolio_response = client.post(
            "/api/v1/portfolios/",
            json={"name": "Test Portfolio"}
        )
        portfolio_id = portfolio_response.json()["id"]
        
        # Add position
        response = client.post(
            f"/api/v1/portfolios/{portfolio_id}/positions",
            json={
                "asset_id": sample_assets[0].id,
                "quantity": 100,
                "cost_basis": 150.0,
                "weight": 0.5,
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["asset_ticker"] == sample_assets[0].ticker
        assert data["quantity"] == 100
        assert data["weight"] == 0.5
        assert data["weight_pct"] == 50.0
    
    def test_add_position_invalid_portfolio(self, client, sample_assets):
        """Test adding position to non-existent portfolio."""
        response = client.post(
            "/api/v1/portfolios/99999/positions",
            json={
                "asset_id": sample_assets[0].id,
                "quantity": 100,
                "cost_basis": 150.0,
                "weight": 0.5,
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_add_position_invalid_asset(self, client):
        """Test adding position with non-existent asset."""
        # Create portfolio
        portfolio_response = client.post(
            "/api/v1/portfolios/",
            json={"name": "Test Portfolio"}
        )
        portfolio_id = portfolio_response.json()["id"]
        
        response = client.post(
            f"/api/v1/portfolios/{portfolio_id}/positions",
            json={
                "asset_id": 99999,
                "quantity": 100,
                "cost_basis": 150.0,
                "weight": 0.5,
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_add_position_invalid_weight(self, client, sample_assets):
        """Test adding position with invalid weight."""
        # Create portfolio
        portfolio_response = client.post(
            "/api/v1/portfolios/",
            json={"name": "Test Portfolio"}
        )
        portfolio_id = portfolio_response.json()["id"]
        
        # Weight > 1 should fail
        response = client.post(
            f"/api/v1/portfolios/{portfolio_id}/positions",
            json={
                "asset_id": sample_assets[0].id,
                "quantity": 100,
                "cost_basis": 150.0,
                "weight": 1.5,
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_update_position_weight(self, client, sample_portfolio):
        """Test updating a position's weight."""
        # Get a position ticker from the portfolio
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        ticker = portfolio_response.json()["positions"][0]["asset_ticker"]
        
        # Update weight
        response = client.patch(
            f"/api/v1/portfolios/{sample_portfolio.id}/positions/{ticker}",
            json={"weight": 0.75}
        )
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_remove_position(self, client, sample_portfolio):
        """Test removing a position from a portfolio."""
        # Get a position ticker
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        ticker = portfolio_response.json()["positions"][0]["asset_ticker"]
        
        # Remove position
        response = client.delete(
            f"/api/v1/portfolios/{sample_portfolio.id}/positions/{ticker}"
        )
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        
        # Verify it's removed
        portfolio_after = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        tickers = [p["asset_ticker"] for p in portfolio_after.json()["positions"]]
        assert ticker not in tickers
    
    def test_remove_position_not_found(self, client, sample_portfolio):
        """Test removing non-existent position."""
        response = client.delete(
            f"/api/v1/portfolios/{sample_portfolio.id}/positions/UNKNOWN"
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
