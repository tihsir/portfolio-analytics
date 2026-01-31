"""
Unit tests for contribution calculator.

Tests verify correctness of performance attribution including:
- Contribution calculation (weight * return)
- Total return summation
- Sorting by contribution
"""

import pytest
from datetime import date

from app.analytics.contribution import ContributionCalculator


class TestContributionCalculator:
    """Test suite for ContributionCalculator."""
    
    def test_basic_contribution_calculation(self):
        """Test basic contribution = weight * return."""
        calc = ContributionCalculator()
        
        positions = [
            {"ticker": "AAPL", "name": "Apple", "weight": 0.5, "return": 0.10},
            {"ticker": "MSFT", "name": "Microsoft", "weight": 0.5, "return": 0.06},
        ]
        
        result = calc.compute(positions)
        
        # AAPL contribution: 0.5 * 0.10 = 0.05
        # MSFT contribution: 0.5 * 0.06 = 0.03
        # Total: 0.08
        assert abs(result.total_return - 0.08) < 0.0001
    
    def test_individual_contributions(self):
        """Verify individual asset contributions."""
        calc = ContributionCalculator()
        
        positions = [
            {"ticker": "AAPL", "name": "Apple", "weight": 0.4, "return": 0.10},
            {"ticker": "MSFT", "name": "Microsoft", "weight": 0.6, "return": 0.05},
        ]
        
        result = calc.compute(positions)
        
        # Find AAPL contribution
        aapl = next(c for c in result.contributions if c.asset_ticker == "AAPL")
        assert abs(aapl.contribution - 0.04) < 0.0001
        
        # Find MSFT contribution
        msft = next(c for c in result.contributions if c.asset_ticker == "MSFT")
        assert abs(msft.contribution - 0.03) < 0.0001
    
    def test_contributions_sorted_by_magnitude(self):
        """Contributions should be sorted by magnitude descending."""
        calc = ContributionCalculator()
        
        positions = [
            {"ticker": "A", "name": "A", "weight": 0.2, "return": 0.05},   # 0.01
            {"ticker": "B", "name": "B", "weight": 0.4, "return": 0.10},   # 0.04
            {"ticker": "C", "name": "C", "weight": 0.4, "return": 0.02},   # 0.008
        ]
        
        result = calc.compute(positions)
        
        # Should be sorted: B (0.04), A (0.01), C (0.008)
        assert result.contributions[0].asset_ticker == "B"
        assert result.contributions[1].asset_ticker == "A"
        assert result.contributions[2].asset_ticker == "C"
    
    def test_negative_returns_contribution(self):
        """Negative returns should produce negative contributions."""
        calc = ContributionCalculator()
        
        positions = [
            {"ticker": "AAPL", "name": "Apple", "weight": 0.5, "return": -0.10},
            {"ticker": "MSFT", "name": "Microsoft", "weight": 0.5, "return": 0.20},
        ]
        
        result = calc.compute(positions)
        
        # AAPL: 0.5 * -0.10 = -0.05
        # MSFT: 0.5 * 0.20 = 0.10
        # Total: 0.05
        assert abs(result.total_return - 0.05) < 0.0001
        
        aapl = next(c for c in result.contributions if c.asset_ticker == "AAPL")
        assert aapl.contribution < 0
    
    def test_contribution_percentage_property(self):
        """Verify contribution percentage conversion."""
        calc = ContributionCalculator()
        
        positions = [
            {"ticker": "AAPL", "name": "Apple", "weight": 0.5, "return": 0.10},
        ]
        
        result = calc.compute(positions)
        
        # 0.05 contribution = 5%
        assert abs(result.contributions[0].contribution_pct - 5.0) < 0.0001
    
    def test_empty_positions_returns_empty_result(self):
        """Empty positions should return empty result."""
        calc = ContributionCalculator()
        result = calc.compute([])
        
        assert result.contributions == []
        assert result.total_return == 0.0
    
    def test_dates_are_preserved(self):
        """Verify date range is captured."""
        calc = ContributionCalculator()
        
        positions = [
            {"ticker": "AAPL", "name": "Apple", "weight": 0.5, "return": 0.10},
        ]
        
        result = calc.compute(
            positions,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 3, 31),
        )
        
        assert result.start_date == date(2024, 1, 1)
        assert result.end_date == date(2024, 3, 31)
    
    def test_compute_from_returns(self):
        """Test compute_from_returns helper method."""
        calc = ContributionCalculator()
        
        asset_returns = {
            "AAPL": 0.10,
            "MSFT": 0.05,
        }
        
        weights = {
            "AAPL": 0.4,
            "MSFT": 0.6,
        }
        
        asset_names = {
            "AAPL": "Apple Inc.",
            "MSFT": "Microsoft Corporation",
        }
        
        result = calc.compute_from_returns(asset_returns, weights, asset_names)
        
        # 0.4*0.10 + 0.6*0.05 = 0.04 + 0.03 = 0.07
        assert abs(result.total_return - 0.07) < 0.0001
    
    def test_sum_of_contributions_equals_total(self):
        """Sum of individual contributions should equal total return."""
        calc = ContributionCalculator()
        
        positions = [
            {"ticker": "A", "name": "A", "weight": 0.3, "return": 0.08},
            {"ticker": "B", "name": "B", "weight": 0.25, "return": -0.02},
            {"ticker": "C", "name": "C", "weight": 0.25, "return": 0.15},
            {"ticker": "D", "name": "D", "weight": 0.2, "return": 0.03},
        ]
        
        result = calc.compute(positions)
        
        sum_contributions = sum(c.contribution for c in result.contributions)
        assert abs(sum_contributions - result.total_return) < 0.0001
