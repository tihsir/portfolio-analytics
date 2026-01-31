"""
Unit tests for risk calculator.

Tests verify correctness of risk metrics including:
- Volatility (daily and annualized)
- Sharpe ratio
- Maximum drawdown
- Value at Risk
"""

import pytest
import numpy as np

from app.analytics.risk import RiskCalculator


class TestRiskCalculator:
    """Test suite for RiskCalculator."""
    
    def test_empty_returns_gives_zero_risk(self):
        """Empty return series should return zero risk."""
        calc = RiskCalculator()
        result = calc.compute([])
        
        assert result.volatility == 0.0
        assert result.daily_volatility == 0.0
        assert result.max_drawdown == 0.0
    
    def test_single_return_gives_zero_volatility(self):
        """Single return cannot produce volatility."""
        calc = RiskCalculator()
        result = calc.compute([0.01])
        
        assert result.daily_volatility == 0.0
    
    def test_daily_volatility_calculation(self, return_series):
        """Verify daily volatility is computed correctly."""
        calc = RiskCalculator()
        result = calc.compute(return_series)
        
        # Compare with numpy calculation
        expected = np.std(return_series, ddof=1)
        assert abs(result.daily_volatility - expected) < 0.0001
    
    def test_annualized_volatility_calculation(self, return_series):
        """Verify annualization of volatility."""
        calc = RiskCalculator()
        result = calc.compute(return_series)
        
        # Annual vol = daily vol * sqrt(252)
        expected_annual = result.daily_volatility * np.sqrt(252)
        assert abs(result.volatility - expected_annual) < 0.0001
    
    def test_volatility_percentage_property(self, return_series):
        """Verify volatility percentage conversion."""
        calc = RiskCalculator()
        result = calc.compute(return_series)
        
        assert abs(result.volatility_pct - result.volatility * 100) < 0.0001
    
    def test_sharpe_ratio_calculation(self):
        """Verify Sharpe ratio calculation."""
        calc = RiskCalculator(risk_free_rate=0.02)  # 2% risk-free
        
        # Returns with known volatility
        returns = [0.01, 0.01, 0.01, 0.01, 0.01]  # Constant 1% daily
        
        result = calc.compute(returns, annualized_return=0.10)  # 10% annual return
        
        # Sharpe = (0.10 - 0.02) / volatility
        # With constant returns, vol is 0, so Sharpe undefined
        # Use varied returns instead
        varied_returns = [0.01, -0.01, 0.02, -0.005, 0.015]
        result = calc.compute(varied_returns, annualized_return=0.10)
        
        if result.volatility > 0:
            expected_sharpe = (0.10 - 0.02) / result.volatility
            assert abs(result.sharpe_ratio - expected_sharpe) < 0.0001
    
    def test_sharpe_ratio_none_without_return(self):
        """Sharpe ratio should be None if annualized return not provided."""
        calc = RiskCalculator()
        result = calc.compute([0.01, -0.01, 0.02])
        
        assert result.sharpe_ratio is None
    
    def test_max_drawdown_calculation(self):
        """Verify maximum drawdown calculation."""
        calc = RiskCalculator()
        
        # Returns that create a known drawdown
        # Start at 100, go to 110 (+10%), drop to 99 (-10%), back to 105
        # Peak is 110, trough is 99, drawdown = (110-99)/110 = 10%
        returns = [0.10, -0.10, 0.0606]  # Approximate
        
        result = calc.compute(returns)
        
        # Max drawdown should be approximately 10%
        assert result.max_drawdown > 0.09
        assert result.max_drawdown < 0.11
    
    def test_max_drawdown_all_positive_returns(self):
        """All positive returns should have small drawdown."""
        calc = RiskCalculator()
        returns = [0.01, 0.02, 0.01, 0.03, 0.01]
        
        result = calc.compute(returns)
        
        # No significant drawdown with all positive returns
        assert result.max_drawdown == 0.0
    
    def test_max_drawdown_percentage_property(self):
        """Verify drawdown percentage conversion."""
        calc = RiskCalculator()
        returns = [0.10, -0.10, 0.05]
        
        result = calc.compute(returns)
        
        assert abs(result.max_drawdown_pct - result.max_drawdown * 100) < 0.0001
    
    def test_var_calculation(self):
        """Verify Value at Risk calculation."""
        calc = RiskCalculator()
        
        # Generate enough returns for VaR
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 100).tolist()
        
        result = calc.compute(returns)
        
        # VaR should be positive (representing loss)
        assert result.var_95 is not None
        assert result.var_95 > 0
    
    def test_var_requires_minimum_history(self):
        """VaR needs sufficient history."""
        calc = RiskCalculator()
        
        # Only 10 returns, not enough
        result = calc.compute([0.01] * 10)
        assert result.var_95 is None
        
        # 30 returns should work
        result = calc.compute([0.01, -0.01] * 15)
        assert result.var_95 is not None
    
    def test_zero_volatility_sharpe_is_none(self):
        """Zero volatility should prevent Sharpe calculation."""
        calc = RiskCalculator()
        
        # All identical returns = zero volatility
        returns = [0.01] * 10
        result = calc.compute(returns, annualized_return=0.10)
        
        # Sharpe is undefined with zero volatility
        assert result.sharpe_ratio is None
    
    def test_risk_free_rate_affects_sharpe(self):
        """Higher risk-free rate should reduce Sharpe ratio."""
        returns = [0.01, -0.01, 0.02, -0.005, 0.015, 0.01, -0.005] * 5
        
        calc_low = RiskCalculator(risk_free_rate=0.01)
        calc_high = RiskCalculator(risk_free_rate=0.05)
        
        result_low = calc_low.compute(returns, annualized_return=0.10)
        result_high = calc_high.compute(returns, annualized_return=0.10)
        
        assert result_low.sharpe_ratio > result_high.sharpe_ratio
