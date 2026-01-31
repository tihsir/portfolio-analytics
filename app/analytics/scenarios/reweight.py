"""
Reweight scenario - adjust weights of existing positions.

This is the most common scenario type for portfolio rebalancing.
"""

from typing import Any
from pydantic import BaseModel, Field, field_validator

from app.analytics.scenarios.base import Scenario


class ReweightConfig(BaseModel):
    """Configuration for reweight scenario."""
    
    new_weights: dict[str, float] = Field(
        description="New weights for specified positions (ticker -> weight)"
    )
    normalize: bool = Field(
        default=True,
        description="If True, normalize weights to sum to 1.0"
    )
    
    @field_validator("new_weights")
    @classmethod
    def validate_weights(cls, v: dict[str, float]) -> dict[str, float]:
        """Validate weight values."""
        for ticker, weight in v.items():
            if weight < 0:
                raise ValueError(f"Weight for {ticker} cannot be negative")
            if weight > 1:
                raise ValueError(f"Weight for {ticker} cannot exceed 1.0")
        return v


class ReweightScenario(Scenario):
    """
    Scenario that reweights existing positions.
    
    Supports partial reweighting - only specified positions are changed,
    others retain their weights (optionally redistributing to maintain
    sum of 1.0).
    
    Usage:
        scenario = ReweightScenario(
            new_weights={"AAPL": 0.3, "MSFT": 0.2},
            normalize=True
        )
        new_weights = scenario.apply(current_weights, {})
    """
    
    def __init__(
        self,
        new_weights: dict[str, float],
        normalize: bool = True,
    ):
        """
        Initialize reweight scenario.
        
        Args:
            new_weights: Target weights for positions to change
            normalize: Whether to normalize final weights to sum to 1.0
        """
        self.config = ReweightConfig(
            new_weights=new_weights,
            normalize=normalize,
        )
    
    @property
    def scenario_type(self) -> str:
        return "reweight"
    
    @property
    def description(self) -> str:
        changes = ", ".join(
            f"{t}={w:.1%}" for t, w in self.config.new_weights.items()
        )
        return f"Reweight positions: {changes}"
    
    def apply(
        self,
        weights: dict[str, float],
        asset_info: dict[str, Any],
    ) -> dict[str, float]:
        """
        Apply reweighting to portfolio.
        
        Strategy:
            1. Start with current weights
            2. Override with new weights for specified positions
            3. Optionally normalize to sum to 1.0
        """
        # Start with copy of current weights
        result = dict(weights)
        
        # Apply new weights
        for ticker, new_weight in self.config.new_weights.items():
            if ticker in result:
                result[ticker] = new_weight
            # Note: if ticker not in result, we ignore it (use AddPositionScenario)
        
        # Normalize if requested
        if self.config.normalize:
            result = self._normalize_weights(result)
        
        return result
    
    def _normalize_weights(self, weights: dict[str, float]) -> dict[str, float]:
        """Normalize weights to sum to 1.0."""
        total = sum(weights.values())
        if total <= 0:
            return weights
        return {ticker: w / total for ticker, w in weights.items()}
    
    def validate(self, weights: dict[str, float]) -> list[str]:
        """Check that all positions to reweight exist."""
        errors = []
        for ticker in self.config.new_weights:
            if ticker not in weights:
                errors.append(f"Position {ticker} not in portfolio")
        return errors
