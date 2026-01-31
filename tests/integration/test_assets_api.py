"""
Integration tests for asset management endpoints.

Tests the full request/response cycle for asset CRUD operations.
"""

import pytest
from fastapi import status


class TestAssetEndpoints:
    """Test suite for /api/v1/assets endpoints."""
    
    def test_create_asset(self, client):
        """Test creating a new asset."""
        response = client.post(
            "/api/v1/assets/",
            json={
                "ticker": "TEST",
                "name": "Test Asset",
                "asset_class": "equity",
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["ticker"] == "TEST"
        assert data["name"] == "Test Asset"
        assert data["asset_class"] == "equity"
        assert "id" in data
    
    def test_create_asset_default_class(self, client):
        """Test creating asset with default asset class."""
        response = client.post(
            "/api/v1/assets/",
            json={
                "ticker": "DEF",
                "name": "Default Class Asset",
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["asset_class"] == "equity"  # Default
    
    def test_create_asset_duplicate_ticker_fails(self, client):
        """Duplicate ticker should be rejected."""
        # Create first
        client.post(
            "/api/v1/assets/",
            json={"ticker": "DUP", "name": "Original"}
        )
        
        # Try to create duplicate
        response = client.post(
            "/api/v1/assets/",
            json={"ticker": "DUP", "name": "Duplicate"}
        )
        
        assert response.status_code == status.HTTP_409_CONFLICT
    
    def test_create_asset_different_classes(self, client):
        """Test creating assets with different classes."""
        classes = ["equity", "fixed_income", "commodity", "real_estate"]
        
        for i, asset_class in enumerate(classes):
            response = client.post(
                "/api/v1/assets/",
                json={
                    "ticker": f"CLS{i}",
                    "name": f"Class Test {i}",
                    "asset_class": asset_class,
                }
            )
            
            assert response.status_code == status.HTTP_201_CREATED
            assert response.json()["asset_class"] == asset_class
    
    def test_list_assets(self, client, sample_assets):
        """Test listing all assets."""
        response = client.get("/api/v1/assets/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) >= len(sample_assets)
    
    def test_get_asset_by_ticker(self, client, sample_assets):
        """Test getting asset by ticker."""
        ticker = sample_assets[0].ticker
        
        response = client.get(f"/api/v1/assets/{ticker}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["ticker"] == ticker
    
    def test_get_asset_not_found(self, client):
        """Test getting non-existent asset."""
        response = client.get("/api/v1/assets/NOTEXIST")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_get_asset_case_insensitive(self, client, sample_assets):
        """Ticker lookup should be case-insensitive."""
        ticker = sample_assets[0].ticker
        
        response = client.get(f"/api/v1/assets/{ticker.lower()}")
        
        assert response.status_code == status.HTTP_200_OK


class TestAssetPriceEndpoints:
    """Test suite for asset price endpoints."""
    
    def test_get_asset_prices(self, client, sample_assets, sample_prices):
        """Test getting price history."""
        ticker = sample_assets[0].ticker
        
        response = client.get(f"/api/v1/assets/{ticker}/prices")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["ticker"] == ticker
        assert "prices" in data
        assert len(data["prices"]) > 0
        assert "count" in data
    
    def test_get_asset_prices_with_date_filter(self, client, sample_assets, sample_prices):
        """Test getting price history with date filter."""
        ticker = sample_assets[0].ticker
        
        response = client.get(
            f"/api/v1/assets/{ticker}/prices",
            params={"start_date": "2024-01-10", "end_date": "2024-01-20"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # All dates should be within range
        for price in data["prices"]:
            assert price["date"] >= "2024-01-10"
            assert price["date"] <= "2024-01-20"
    
    def test_get_asset_prices_not_found(self, client):
        """Test getting prices for non-existent asset."""
        response = client.get("/api/v1/assets/NOTEXIST/prices")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_get_latest_price(self, client, sample_assets, sample_prices):
        """Test getting latest price."""
        ticker = sample_assets[0].ticker
        
        response = client.get(f"/api/v1/assets/{ticker}/price/latest")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["ticker"] == ticker
        assert "price" in data
        assert data["price"] > 0
    
    def test_get_latest_price_no_history(self, client):
        """Test getting latest price when no history exists."""
        # Create asset without prices
        client.post(
            "/api/v1/assets/",
            json={"ticker": "NOPRICES", "name": "No Prices"}
        )
        
        response = client.get("/api/v1/assets/NOPRICES/price/latest")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
