"""
Unit tests for returns calculator.

Tests verify correctness of return calculations including:
- Daily return computation
- Cumulative return computation
- Annualized return computation
- Edge cases (empty data, single price, etc.)
"""

import pytest
from datetime import date

from app.analytics.returns import ReturnsCalculator


class TestReturnsCalculator:
    """Test suite for ReturnsCalculator."""
    
    def test_empty_prices_returns_empty_result(self):
        """Empty price list should return empty metrics."""
        calc = ReturnsCalculator()
        result = calc.compute([])
        
        assert result.daily_returns == []
        assert result.cumulative_return == 0.0
        assert result.annualized_return is None
    
    def test_single_price_returns_no_returns(self):
        """Single price cannot produce returns."""
        calc = ReturnsCalculator()
        result = calc.compute([100.0])
        
        assert result.daily_returns == []
        assert result.cumulative_return == 0.0
    
    def test_daily_returns_calculation(self, price_series):
        """Verify daily returns are computed correctly."""
        calc = ReturnsCalculator()
        result = calc.compute(price_series)
        
        # Manual calculation: (102-100)/100 = 0.02 (2%)
        assert len(result.daily_returns) == len(price_series) - 1
        assert abs(result.daily_returns[0] - 0.02) < 0.0001
        
        # (101-102)/102 = -0.0098 (-0.98%)
        assert abs(result.daily_returns[1] - (-0.0098)) < 0.0001
    
    def test_cumulative_return_calculation(self, price_series):
        """Verify cumulative return is computed correctly."""
        calc = ReturnsCalculator()
        result = calc.compute(price_series)
        
        # (110 - 100) / 100 = 0.10 (10%)
        expected = (price_series[-1] - price_series[0]) / price_series[0]
        assert abs(result.cumulative_return - expected) < 0.0001
    
    def test_cumulative_return_percentage(self, price_series):
        """Verify cumulative return percentage property."""
        calc = ReturnsCalculator()
        result = calc.compute(price_series)
        
        assert abs(result.cumulative_return_pct - 10.0) < 0.1
    
    def test_annualized_return_requires_minimum_data(self):
        """Annualized return needs at least ~1 month of data."""
        calc = ReturnsCalculator()
        
        # 10 prices = 9 returns, not enough
        prices = [100.0 + i for i in range(10)]
        result = calc.compute(prices)
        assert result.annualized_return is None
        
        # 30 prices = 29 returns, should be enough
        prices = [100.0 + i * 0.1 for i in range(30)]
        result = calc.compute(prices)
        assert result.annualized_return is not None
    
    def test_annualized_return_calculation(self):
        """Verify annualized return calculation."""
        calc = ReturnsCalculator()
        
        # Create 252 prices with 10% total return
        prices = [100.0]
        for _ in range(251):
            # Small daily return to get ~10% annual
            prices.append(prices[-1] * 1.0004)
        
        result = calc.compute(prices)
        
        # Should be approximately the cumulative return (1 year)
        assert result.annualized_return is not None
        assert abs(result.annualized_return - result.cumulative_return) < 0.01
    
    def test_dates_are_preserved(self):
        """Verify date range is captured in result."""
        calc = ReturnsCalculator()
        prices = [100.0, 105.0, 110.0]
        dates = [date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3)]
        
        result = calc.compute(prices, dates)
        
        assert result.start_date == date(2024, 1, 1)
        assert result.end_date == date(2024, 1, 3)
    
    def test_negative_prices_raise_error(self):
        """Negative prices should raise ValueError."""
        calc = ReturnsCalculator()
        
        with pytest.raises(ValueError, match="Prices must be positive"):
            calc.compute([100.0, -50.0, 110.0])
    
    def test_zero_prices_raise_error(self):
        """Zero prices should raise ValueError."""
        calc = ReturnsCalculator()
        
        with pytest.raises(ValueError, match="Prices must be positive"):
            calc.compute([100.0, 0.0, 110.0])
    
    def test_log_returns_calculation(self):
        """Verify log returns option works correctly."""
        calc = ReturnsCalculator(use_log_returns=True)
        prices = [100.0, 110.0]  # 10% simple return
        
        result = calc.compute(prices)
        
        # Log return of 10% simple return is ln(1.1) ≈ 0.0953
        import math
        expected = math.log(1.1)
        assert abs(result.daily_returns[0] - expected) < 0.0001
    
    def test_weighted_returns_calculation(self):
        """Verify weighted portfolio returns."""
        calc = ReturnsCalculator()
        
        # Two assets with returns
        asset_returns = [
            [0.01, 0.02, -0.01],  # Asset 1
            [0.02, -0.01, 0.03],  # Asset 2
        ]
        weights = [0.6, 0.4]  # 60/40 split
        
        portfolio_returns = calc.compute_weighted_returns(asset_returns, weights)
        
        # Day 1: 0.6*0.01 + 0.4*0.02 = 0.006 + 0.008 = 0.014
        assert abs(portfolio_returns[0] - 0.014) < 0.0001
        
        # Day 2: 0.6*0.02 + 0.4*(-0.01) = 0.012 - 0.004 = 0.008
        assert abs(portfolio_returns[1] - 0.008) < 0.0001
    
    def test_weighted_returns_normalizes_weights(self):
        """Weighted returns should normalize weights if needed."""
        calc = ReturnsCalculator()
        
        asset_returns = [
            [0.10],  # 10% return
            [0.10],  # 10% return
        ]
        weights = [1.0, 1.0]  # Sum to 2, should normalize
        
        portfolio_returns = calc.compute_weighted_returns(asset_returns, weights)
        
        # After normalization: 0.5*0.10 + 0.5*0.10 = 0.10
        assert abs(portfolio_returns[0] - 0.10) < 0.0001
