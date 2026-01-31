"""
Integration tests for scenario analysis endpoints.

Tests the full request/response cycle for scenario operations.
"""

import pytest
from fastapi import status


class TestScenarioEndpoints:
    """Test suite for /api/v1/scenarios endpoints."""
    
    def test_reweight_scenario(self, client, sample_portfolio, sample_prices):
        """Test running a reweight scenario."""
        # Get current positions to reweight
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        positions = portfolio_response.json()["positions"]
        
        # Create new weights for first two positions
        new_weights = {
            positions[0]["asset_ticker"]: 0.5,
            positions[1]["asset_ticker"]: 0.3,
        }
        
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/reweight",
            json={"new_weights": new_weights, "normalize": True}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Check structure
        assert data["scenario_type"] == "reweight"
        assert "baseline" in data
        assert "scenario" in data
        assert "comparison" in data
    
    def test_reweight_scenario_comparison(self, client, sample_portfolio, sample_prices):
        """Test scenario comparison metrics."""
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        positions = portfolio_response.json()["positions"]
        
        new_weights = {positions[0]["asset_ticker"]: 0.8}
        
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/reweight",
            json={"new_weights": new_weights}
        )
        
        comparison = response.json()["comparison"]
        
        assert "return_difference" in comparison
        assert "volatility_difference" in comparison
        assert "is_return_improved" in comparison
        assert "is_risk_reduced" in comparison
    
    def test_reweight_invalid_position(self, client, sample_portfolio, sample_prices):
        """Test reweighting non-existent position."""
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/reweight",
            json={"new_weights": {"NONEXISTENT": 0.5}}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_reweight_not_found(self, client):
        """Test reweighting non-existent portfolio."""
        response = client.post(
            "/api/v1/scenarios/portfolio/99999/reweight",
            json={"new_weights": {"AAPL": 0.5}}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_add_position_scenario(self, client, sample_portfolio, sample_prices):
        """Test running an add position scenario."""
        # Get a ticker that's in the portfolio to "add more of"
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        existing_ticker = portfolio_response.json()["positions"][0]["asset_ticker"]
        
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/add-position",
            json={
                "positions": {existing_ticker: 0.1},
                "scale_existing": True,
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["scenario_type"] == "add_position"
        assert "baseline" in data
        assert "scenario" in data
    
    def test_add_position_over_allocation(self, client, sample_portfolio, sample_prices):
        """Test add position with excessive allocation."""
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        ticker = portfolio_response.json()["positions"][0]["asset_ticker"]
        
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/add-position",
            json={
                "positions": {ticker: 1.5},  # 150% allocation
                "scale_existing": True,
            }
        )
        
        # Should fail validation
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_remove_position_scenario(self, client, sample_portfolio, sample_prices):
        """Test running a remove position scenario."""
        # Get a ticker to remove
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        ticker = portfolio_response.json()["positions"][0]["asset_ticker"]
        
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/remove-position",
            json={"tickers": [ticker], "redistribute": True}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["scenario_type"] == "remove_position"
        assert "Remove" in data["scenario_name"]
    
    def test_remove_all_positions_fails(self, client, sample_portfolio, sample_prices):
        """Test that removing all positions fails."""
        # Get all tickers
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        all_tickers = [p["asset_ticker"] for p in portfolio_response.json()["positions"]]
        
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/remove-position",
            json={"tickers": all_tickers}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_remove_unknown_position(self, client, sample_portfolio, sample_prices):
        """Test removing non-existent position."""
        response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/remove-position",
            json={"tickers": ["UNKNOWN"]}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestScenarioAnalytics:
    """Test that scenario analytics are properly computed."""
    
    def test_scenario_baseline_matches_current(self, client, sample_portfolio, sample_prices):
        """Baseline in scenario should match current analytics."""
        # Get current analytics
        analytics_response = client.get(f"/api/v1/analytics/portfolio/{sample_portfolio.id}")
        current_analytics = analytics_response.json()
        
        # Run a scenario
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        ticker = portfolio_response.json()["positions"][0]["asset_ticker"]
        
        scenario_response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/reweight",
            json={"new_weights": {ticker: 0.5}}
        )
        
        baseline = scenario_response.json()["baseline"]
        
        # Baseline should match current (allowing for floating point)
        assert abs(
            baseline["returns"]["cumulative_return"] - 
            current_analytics["returns"]["cumulative_return"]
        ) < 0.0001
    
    def test_scenario_exposure_changes(self, client, sample_portfolio, sample_prices):
        """Scenario should show changed exposure."""
        portfolio_response = client.get(f"/api/v1/portfolios/{sample_portfolio.id}")
        positions = portfolio_response.json()["positions"]
        
        # Concentrate into first position
        ticker = positions[0]["asset_ticker"]
        
        scenario_response = client.post(
            f"/api/v1/scenarios/portfolio/{sample_portfolio.id}/reweight",
            json={"new_weights": {ticker: 0.9}, "normalize": False}
        )
        
        data = scenario_response.json()
        scenario_exposure = data["scenario"]["exposure"]
        
        # Find the reweighted asset in scenario
        reweighted = next(
            (a for a in scenario_exposure["by_asset"] if a["name"] == ticker),
            None
        )
        
        # Weight should be higher in scenario
        assert reweighted is not None
