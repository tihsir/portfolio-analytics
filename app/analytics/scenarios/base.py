"""
Base classes for scenario analysis.

Provides abstract base class and result types for scenarios.
"""

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional, Any
from pydantic import BaseModel, Field

from app.analytics.results import PortfolioAnalytics


class ScenarioResult(BaseModel):
    """
    Result of a scenario analysis comparing baseline to modified portfolio.
    
    Contains analytics for both the original and modified portfolios,
    plus computed differences for key metrics.
    """
    
    scenario_name: str = Field(description="Name/description of the scenario")
    scenario_type: str = Field(description="Type of scenario applied")
    
    baseline: PortfolioAnalytics = Field(description="Original portfolio analytics")
    scenario: PortfolioAnalytics = Field(description="Modified portfolio analytics")
    
    # Computed differences (scenario - baseline)
    return_difference: float = Field(
        default=0.0,
        description="Difference in cumulative return"
    )
    volatility_difference: float = Field(
        default=0.0,
        description="Difference in annualized volatility"
    )
    sharpe_difference: Optional[float] = Field(
        default=None,
        description="Difference in Sharpe ratio"
    )
    
    computed_at: date = Field(
        default_factory=date.today,
        description="When the analysis was performed"
    )
    
    @property
    def is_return_improved(self) -> bool:
        """Check if scenario improved returns."""
        return self.return_difference > 0
    
    @property
    def is_risk_reduced(self) -> bool:
        """Check if scenario reduced volatility."""
        return self.volatility_difference < 0
    
    @property
    def is_sharpe_improved(self) -> bool:
        """Check if scenario improved risk-adjusted returns."""
        if self.sharpe_difference is None:
            return False
        return self.sharpe_difference > 0


class ScenarioConfig(BaseModel):
    """Base configuration for scenarios."""
    pass


class Scenario(ABC):
    """
    Abstract base class for scenario analysis.
    
    Subclasses implement specific scenario types by defining
    how to modify a portfolio's composition.
    
    Design Pattern:
        This uses the Strategy pattern, allowing different scenario
        types to be applied polymorphically.
    
    To add a new scenario type:
        1. Create a new subclass of Scenario
        2. Implement the apply() method
        3. Register in scenarios/__init__.py
    """
    
    @property
    @abstractmethod
    def scenario_type(self) -> str:
        """Return the type identifier for this scenario."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Return a human-readable description of the scenario."""
        pass
    
    @abstractmethod
    def apply(
        self,
        weights: dict[str, float],
        asset_info: dict[str, Any],
    ) -> dict[str, float]:
        """
        Apply the scenario to produce new weights.
        
        Args:
            weights: Current portfolio weights (ticker -> weight)
            asset_info: Additional asset information that might be needed
                       (e.g., asset classes, prices)
            
        Returns:
            Modified weights (ticker -> new_weight)
            
        Notes:
            - Does not modify the input dict
            - Returned weights may not sum to 1.0 (handled by engine)
        """
        pass
    
    def validate(self, weights: dict[str, float]) -> list[str]:
        """
        Validate that the scenario can be applied.
        
        Args:
            weights: Current portfolio weights
            
        Returns:
            List of error messages (empty if valid)
        """
        return []
