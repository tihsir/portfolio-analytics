"""
Add position scenario - add new positions to portfolio.

Useful for analyzing the impact of portfolio diversification.
"""

from typing import Any

from app.analytics.scenarios.base import Scenario


class AddPositionScenario(Scenario):
    """
    Scenario that adds new positions to the portfolio.
    
    When adding positions, existing weights are scaled down proportionally
    to make room for the new allocation.
    
    Usage:
        scenario = AddPositionScenario(
            positions={"GOOG": 0.1, "AMZN": 0.1},
        )
        new_weights = scenario.apply(current_weights, {})
    """
    
    def __init__(
        self,
        positions: dict[str, float],
        scale_existing: bool = True,
    ):
        """
        Initialize add position scenario.
        
        Args:
            positions: New positions to add (ticker -> weight)
            scale_existing: If True, scale down existing positions to make room.
                          If False, just add (may result in weights > 1.0)
        """
        self.positions = positions
        self.scale_existing = scale_existing
    
    @property
    def scenario_type(self) -> str:
        return "add_position"
    
    @property
    def description(self) -> str:
        additions = ", ".join(
            f"{t}={w:.1%}" for t, w in self.positions.items()
        )
        return f"Add positions: {additions}"
    
    def apply(
        self,
        weights: dict[str, float],
        asset_info: dict[str, Any],
    ) -> dict[str, float]:
        """
        Add new positions to portfolio.
        
        Strategy:
            1. Calculate total weight being added
            2. Scale down existing positions proportionally
            3. Add new positions
        """
        result = dict(weights)
        
        # Calculate new allocation total
        new_allocation = sum(self.positions.values())
        
        if self.scale_existing and new_allocation > 0:
            # Scale factor for existing positions
            # E.g., if adding 20%, existing positions scale to 80%
            current_total = sum(result.values())
            remaining = max(0, 1.0 - new_allocation)
            
            if current_total > 0:
                scale_factor = remaining / current_total
                result = {t: w * scale_factor for t, w in result.items()}
        
        # Add new positions
        for ticker, weight in self.positions.items():
            if ticker in result:
                # If already exists, add to weight
                result[ticker] += weight
            else:
                result[ticker] = weight
        
        return result
    
    def validate(self, weights: dict[str, float]) -> list[str]:
        """Validate the scenario parameters."""
        errors = []
        
        total_new = sum(self.positions.values())
        if total_new > 1.0:
            errors.append(f"Total new allocation ({total_new:.1%}) exceeds 100%")
        
        for ticker, weight in self.positions.items():
            if weight < 0:
                errors.append(f"Weight for {ticker} cannot be negative")
        
        return errors
