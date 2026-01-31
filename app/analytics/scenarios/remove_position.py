"""
Remove position scenario - remove positions from portfolio.

Useful for analyzing concentration risk or exit strategies.
"""

from typing import Any

from app.analytics.scenarios.base import Scenario


class RemovePositionScenario(Scenario):
    """
    Scenario that removes positions from the portfolio.
    
    Removed weight is redistributed proportionally to remaining positions
    to maintain a fully invested portfolio.
    
    Usage:
        scenario = RemovePositionScenario(
            tickers=["AAPL", "TSLA"],
        )
        new_weights = scenario.apply(current_weights, {})
    """
    
    def __init__(
        self,
        tickers: list[str],
        redistribute: bool = True,
    ):
        """
        Initialize remove position scenario.
        
        Args:
            tickers: Tickers of positions to remove
            redistribute: If True, redistribute weight to remaining positions.
                        If False, freed weight becomes cash.
        """
        self.tickers = tickers
        self.redistribute = redistribute
    
    @property
    def scenario_type(self) -> str:
        return "remove_position"
    
    @property
    def description(self) -> str:
        return f"Remove positions: {', '.join(self.tickers)}"
    
    def apply(
        self,
        weights: dict[str, float],
        asset_info: dict[str, Any],
    ) -> dict[str, float]:
        """
        Remove positions from portfolio.
        
        Strategy:
            1. Remove specified positions
            2. If redistribute=True, scale up remaining positions
        """
        result = dict(weights)
        
        # Track weight being removed
        removed_weight = 0.0
        
        # Remove positions
        for ticker in self.tickers:
            if ticker in result:
                removed_weight += result[ticker]
                del result[ticker]
        
        # Redistribute if requested
        if self.redistribute and removed_weight > 0 and result:
            remaining_total = sum(result.values())
            if remaining_total > 0:
                # Scale up remaining positions proportionally
                scale_factor = (remaining_total + removed_weight) / remaining_total
                result = {t: w * scale_factor for t, w in result.items()}
        
        return result
    
    def validate(self, weights: dict[str, float]) -> list[str]:
        """Validate that positions exist."""
        errors = []
        
        for ticker in self.tickers:
            if ticker not in weights:
                errors.append(f"Position {ticker} not in portfolio")
        
        # Check we're not removing everything
        remaining = set(weights.keys()) - set(self.tickers)
        if not remaining:
            errors.append("Cannot remove all positions from portfolio")
        
        return errors
