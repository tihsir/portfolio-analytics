"""
Unit tests for scenario analysis.

Tests verify correctness of scenario transformations including:
- Reweight scenario
- Add position scenario
- Remove position scenario
"""

import pytest

from app.analytics.scenarios import (
    ReweightScenario,
    AddPositionScenario,
    RemovePositionScenario,
)


class TestReweightScenario:
    """Test suite for ReweightScenario."""
    
    def test_basic_reweight(self):
        """Test basic weight adjustment."""
        scenario = ReweightScenario(
            new_weights={"AAPL": 0.5, "MSFT": 0.3},
            normalize=False,
        )
        
        current = {"AAPL": 0.3, "MSFT": 0.4, "GOOGL": 0.3}
        result = scenario.apply(current, {})
        
        assert result["AAPL"] == 0.5
        assert result["MSFT"] == 0.3
        assert result["GOOGL"] == 0.3  # Unchanged
    
    def test_reweight_with_normalization(self):
        """Test weight normalization."""
        scenario = ReweightScenario(
            new_weights={"AAPL": 0.6},
            normalize=True,
        )
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        result = scenario.apply(current, {})
        
        # After setting AAPL to 0.6, MSFT stays 0.5
        # Total = 1.1, so normalized: AAPL = 0.6/1.1, MSFT = 0.5/1.1
        total = sum(result.values())
        assert abs(total - 1.0) < 0.0001
    
    def test_reweight_unknown_ticker_ignored(self):
        """Unknown tickers should be ignored."""
        scenario = ReweightScenario(
            new_weights={"UNKNOWN": 0.5},
            normalize=False,
        )
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        result = scenario.apply(current, {})
        
        # Original weights unchanged
        assert result["AAPL"] == 0.5
        assert result["MSFT"] == 0.5
        assert "UNKNOWN" not in result
    
    def test_reweight_validation(self):
        """Validation should detect missing positions."""
        scenario = ReweightScenario(new_weights={"AAPL": 0.5, "UNKNOWN": 0.3})
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        errors = scenario.validate(current)
        
        assert len(errors) == 1
        assert "UNKNOWN" in errors[0]
    
    def test_reweight_description(self):
        """Scenario should have descriptive name."""
        scenario = ReweightScenario(new_weights={"AAPL": 0.5})
        
        assert "Reweight" in scenario.description
        assert "AAPL" in scenario.description
    
    def test_reweight_type(self):
        """Scenario type should be 'reweight'."""
        scenario = ReweightScenario(new_weights={})
        assert scenario.scenario_type == "reweight"


class TestAddPositionScenario:
    """Test suite for AddPositionScenario."""
    
    def test_add_new_position(self):
        """Test adding a new position."""
        scenario = AddPositionScenario(
            positions={"GOOG": 0.2},
            scale_existing=True,
        )
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        result = scenario.apply(current, {})
        
        assert "GOOG" in result
        assert result["GOOG"] == 0.2
        
        # Existing should be scaled to 80%
        assert abs(result["AAPL"] + result["MSFT"] - 0.8) < 0.0001
    
    def test_add_without_scaling(self):
        """Test adding without scaling existing."""
        scenario = AddPositionScenario(
            positions={"GOOG": 0.2},
            scale_existing=False,
        )
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        result = scenario.apply(current, {})
        
        # Total should now be 1.2 (leveraged)
        total = sum(result.values())
        assert abs(total - 1.2) < 0.0001
    
    def test_add_to_existing_position(self):
        """Adding to existing position should increase weight."""
        scenario = AddPositionScenario(
            positions={"AAPL": 0.1},
            scale_existing=False,
        )
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        result = scenario.apply(current, {})
        
        assert result["AAPL"] == 0.6
    
    def test_add_validation_too_much_allocation(self):
        """Validation should warn about over-allocation."""
        scenario = AddPositionScenario(positions={"GOOG": 0.6, "AMZN": 0.6})
        
        current = {"AAPL": 0.5}
        errors = scenario.validate(current)
        
        assert len(errors) >= 1
        assert "120%" in errors[0] or "exceeds" in errors[0].lower()
    
    def test_add_description(self):
        """Scenario should have descriptive name."""
        scenario = AddPositionScenario(positions={"GOOG": 0.1})
        
        assert "Add" in scenario.description
        assert "GOOG" in scenario.description
    
    def test_add_type(self):
        """Scenario type should be 'add_position'."""
        scenario = AddPositionScenario(positions={})
        assert scenario.scenario_type == "add_position"


class TestRemovePositionScenario:
    """Test suite for RemovePositionScenario."""
    
    def test_remove_position(self):
        """Test removing a position."""
        scenario = RemovePositionScenario(
            tickers=["AAPL"],
            redistribute=True,
        )
        
        current = {"AAPL": 0.4, "MSFT": 0.3, "GOOGL": 0.3}
        result = scenario.apply(current, {})
        
        assert "AAPL" not in result
        
        # Remaining should sum to 1.0
        total = sum(result.values())
        assert abs(total - 1.0) < 0.0001
    
    def test_remove_without_redistribute(self):
        """Test removing without redistribution (cash)."""
        scenario = RemovePositionScenario(
            tickers=["AAPL"],
            redistribute=False,
        )
        
        current = {"AAPL": 0.4, "MSFT": 0.3, "GOOGL": 0.3}
        result = scenario.apply(current, {})
        
        assert "AAPL" not in result
        
        # Remaining should sum to 0.6 (40% goes to cash)
        total = sum(result.values())
        assert abs(total - 0.6) < 0.0001
    
    def test_remove_multiple_positions(self):
        """Test removing multiple positions at once."""
        scenario = RemovePositionScenario(
            tickers=["AAPL", "MSFT"],
            redistribute=True,
        )
        
        current = {"AAPL": 0.3, "MSFT": 0.3, "GOOGL": 0.2, "AMZN": 0.2}
        result = scenario.apply(current, {})
        
        assert "AAPL" not in result
        assert "MSFT" not in result
        assert len(result) == 2
        
        # GOOGL and AMZN should sum to 1.0
        total = sum(result.values())
        assert abs(total - 1.0) < 0.0001
    
    def test_remove_validation_unknown_ticker(self):
        """Validation should detect unknown positions."""
        scenario = RemovePositionScenario(tickers=["UNKNOWN"])
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        errors = scenario.validate(current)
        
        assert len(errors) == 1
        assert "UNKNOWN" in errors[0]
    
    def test_remove_validation_all_positions(self):
        """Cannot remove all positions."""
        scenario = RemovePositionScenario(tickers=["AAPL", "MSFT"])
        
        current = {"AAPL": 0.5, "MSFT": 0.5}
        errors = scenario.validate(current)
        
        assert len(errors) == 1
        assert "all positions" in errors[0].lower()
    
    def test_remove_description(self):
        """Scenario should have descriptive name."""
        scenario = RemovePositionScenario(tickers=["AAPL", "MSFT"])
        
        assert "Remove" in scenario.description
        assert "AAPL" in scenario.description
        assert "MSFT" in scenario.description
    
    def test_remove_type(self):
        """Scenario type should be 'remove_position'."""
        scenario = RemovePositionScenario(tickers=[])
        assert scenario.scenario_type == "remove_position"
