"""
Integration tests for analytics endpoints.

Tests the full request/response cycle for portfolio analytics.
"""

import pytest
from fastapi import status


class TestAnalyticsEndpoints:
    """Test suite for /api/v1/analytics endpoints."""
    
    def test_get_portfolio_analytics(self, client, sample_portfolio, sample_prices):
        """Test getting full portfolio analytics."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Check structure
        assert data["portfolio_id"] == sample_portfolio.id
        assert "returns" in data
        assert "risk" in data
        assert "exposure" in data
        assert "contribution" in data
    
    def test_analytics_returns_structure(self, client, sample_portfolio, sample_prices):
        """Test return metrics structure."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        returns = response.json()["returns"]
        
        assert "cumulative_return" in returns
        assert "cumulative_return_pct" in returns
        assert "annualized_return" in returns
        assert "start_date" in returns
        assert "end_date" in returns
    
    def test_analytics_risk_structure(self, client, sample_portfolio, sample_prices):
        """Test risk metrics structure."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        risk = response.json()["risk"]
        
        assert "volatility" in risk
        assert "volatility_pct" in risk
        assert "sharpe_ratio" in risk
        assert "max_drawdown" in risk
        assert "var_95" in risk
    
    def test_analytics_exposure_structure(self, client, sample_portfolio, sample_prices):
        """Test exposure breakdown structure."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        exposure = response.json()["exposure"]
        
        assert "by_asset_class" in exposure
        assert "by_asset" in exposure
        assert "total_market_value" in exposure
        assert "cash_weight" in exposure
        
        # Verify by_asset_class has entries
        assert len(exposure["by_asset_class"]) > 0
    
    def test_analytics_contribution_structure(self, client, sample_portfolio, sample_prices):
        """Test contribution breakdown structure."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        contribution = response.json()["contribution"]
        
        assert "contributions" in contribution
        assert "total_return" in contribution
        
        # Each contribution should have required fields
        if contribution["contributions"]:
            contrib = contribution["contributions"][0]
            assert "asset_ticker" in contrib
            assert "weight" in contrib
            assert "contribution" in contrib
    
    def test_analytics_with_date_range(self, client, sample_portfolio, sample_prices):
        """Test analytics with date range filter."""
        response = client.get(
            f"/api/v1/analytics/portfolio/{sample_portfolio.id}",
            params={"start_date": "2024-01-10", "end_date": "2024-02-01"}
        )
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_not_found(self, client):
        """Test analytics for non-existent portfolio."""
        response = client.get("/api/v1/analytics/portfolio/99999")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_returns_only_endpoint(self, client, sample_portfolio, sample_prices):
        """Test returns-only endpoint."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}/returns")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "cumulative_return" in data
        assert "risk" not in data  # Should not include risk
    
    def test_risk_only_endpoint(self, client, sample_portfolio, sample_prices):
        """Test risk-only endpoint."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}/risk")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "volatility" in data
        assert "returns" not in data  # Should not include returns object
    
    def test_exposure_only_endpoint(self, client, sample_portfolio, sample_prices):
        """Test exposure-only endpoint."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}/exposure")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "by_asset_class" in data
        assert "by_asset" in data


class TestAnalyticsValues:
    """Test that analytics values are reasonable."""
    
    def test_weights_sum_to_one(self, client, sample_portfolio, sample_prices):
        """Portfolio weights should approximately sum to 1."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        exposure = response.json()["exposure"]
        
        total_weight = sum(a["weight"] for a in exposure["by_asset"]) + exposure["cash_weight"]
        assert abs(total_weight - 1.0) < 0.01
    
    def test_contributions_sum_to_total_return(self, client, sample_portfolio, sample_prices):
        """Contributions should sum to total return."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        contribution = response.json()["contribution"]
        
        sum_contributions = sum(c["contribution"] for c in contribution["contributions"])
        assert abs(sum_contributions - contribution["total_return"]) < 0.0001
    
    def test_volatility_is_positive(self, client, sample_portfolio, sample_prices):
        """Volatility should be non-negative."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        risk = response.json()["risk"]
        
        assert risk["volatility"] >= 0
    
    def test_max_drawdown_is_bounded(self, client, sample_portfolio, sample_prices):
        """Max drawdown should be between 0 and 1."""
        response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        risk = response.json()["risk"]
        
        assert 0 <= risk["max_drawdown"] <= 1
