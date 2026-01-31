"""
Unit tests for exposure calculator.

Tests verify correctness of exposure analysis including:
- Asset class breakdown
- Individual asset exposures
- Cash weight calculation
"""

import pytest
from decimal import Decimal

from app.analytics.exposure import ExposureCalculator
from app.models import AssetClass


class TestExposureCalculator:
    """Test suite for ExposureCalculator."""
    
    def test_compute_from_weights_basic(self):
        """Test basic exposure computation from weights."""
        calc = ExposureCalculator()
        
        weights = {
            "AAPL": 0.3,
            "MSFT": 0.25,
            "BND": 0.25,
            "GLD": 0.2,
        }
        
        asset_classes = {
            "AAPL": AssetClass.EQUITY,
            "MSFT": AssetClass.EQUITY,
            "BND": AssetClass.FIXED_INCOME,
            "GLD": AssetClass.COMMODITY,
        }
        
        result = calc.compute_from_weights(weights, asset_classes)
        
        # Verify asset class aggregation
        assert abs(result.by_asset_class["equity"] - 0.55) < 0.001
        assert abs(result.by_asset_class["fixed_income"] - 0.25) < 0.001
        assert abs(result.by_asset_class["commodity"] - 0.20) < 0.001
    
    def test_compute_from_weights_with_cash(self):
        """Test cash weight calculation when weights don't sum to 1."""
        calc = ExposureCalculator()
        
        weights = {
            "AAPL": 0.4,
            "MSFT": 0.3,
        }  # Only 70% invested
        
        asset_classes = {
            "AAPL": AssetClass.EQUITY,
            "MSFT": AssetClass.EQUITY,
        }
        
        result = calc.compute_from_weights(weights, asset_classes)
        
        # Cash weight should be 30%
        assert abs(result.cash_weight - 0.30) < 0.001
    
    def test_compute_from_weights_sorted_by_weight(self):
        """Verify assets are sorted by weight descending."""
        calc = ExposureCalculator()
        
        weights = {
            "AAPL": 0.1,
            "MSFT": 0.5,
            "GOOGL": 0.3,
        }
        
        asset_classes = {k: AssetClass.EQUITY for k in weights}
        
        result = calc.compute_from_weights(weights, asset_classes)
        
        # Should be sorted: MSFT (0.5), GOOGL (0.3), AAPL (0.1)
        assert result.by_asset[0].name == "MSFT"
        assert result.by_asset[1].name == "GOOGL"
        assert result.by_asset[2].name == "AAPL"
    
    def test_compute_from_weights_with_market_values(self):
        """Test market value calculation."""
        calc = ExposureCalculator()
        
        weights = {
            "AAPL": 0.5,
            "MSFT": 0.5,
        }
        
        asset_classes = {
            "AAPL": AssetClass.EQUITY,
            "MSFT": AssetClass.EQUITY,
        }
        
        market_values = {
            "AAPL": 50000.0,
            "MSFT": 50000.0,
        }
        
        result = calc.compute_from_weights(weights, asset_classes, market_values)
        
        assert result.total_market_value == 100000.0
    
    def test_no_cash_when_fully_invested(self):
        """Cash weight should be 0 when weights sum to 1."""
        calc = ExposureCalculator()
        
        weights = {
            "AAPL": 0.5,
            "MSFT": 0.5,
        }
        
        asset_classes = {
            "AAPL": AssetClass.EQUITY,
            "MSFT": AssetClass.EQUITY,
        }
        
        result = calc.compute_from_weights(weights, asset_classes)
        
        assert result.cash_weight == 0.0
    
    def test_leveraged_portfolio_no_negative_cash(self):
        """Weights > 1 should not produce negative cash."""
        calc = ExposureCalculator()
        
        weights = {
            "AAPL": 0.7,
            "MSFT": 0.5,
        }  # 120% invested (leveraged)
        
        asset_classes = {
            "AAPL": AssetClass.EQUITY,
            "MSFT": AssetClass.EQUITY,
        }
        
        result = calc.compute_from_weights(weights, asset_classes)
        
        # Cash weight should be 0, not negative
        assert result.cash_weight == 0.0
    
    def test_weight_percentage_property(self):
        """Verify weight percentage conversion."""
        calc = ExposureCalculator()
        
        weights = {"AAPL": 0.25}
        asset_classes = {"AAPL": AssetClass.EQUITY}
        
        result = calc.compute_from_weights(weights, asset_classes)
        
        assert result.by_asset[0].weight_pct == 25.0
    
    def test_empty_weights_returns_empty_result(self):
        """Empty weights should return empty exposure."""
        calc = ExposureCalculator()
        
        result = calc.compute_from_weights({}, {})
        
        assert result.by_asset_class == {}
        assert result.by_asset == []
        assert result.cash_weight == 1.0  # 100% cash
    
    def test_missing_asset_class_defaults_to_equity(self):
        """Missing asset class should default to equity."""
        calc = ExposureCalculator()
        
        weights = {"UNKNOWN": 0.5}
        asset_classes = {}  # Empty - no classes defined
        
        result = calc.compute_from_weights(weights, asset_classes)
        
        # Should default to equity
        assert "equity" in result.by_asset_class
        assert abs(result.by_asset_class["equity"] - 0.5) < 0.001
