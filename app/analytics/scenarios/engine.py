"""
Scenario analysis engine.

Orchestrates scenario application and analytics comparison.
"""

from datetime import date
from typing import Optional, Any
from sqlalchemy.orm import Session

from app.models import Portfolio, Asset, Position, PortfolioPosition
from app.analytics.engine import AnalyticsEngine
from app.analytics.scenarios.base import Scenario, ScenarioResult


class ScenarioEngine:
    """
    Engine for running scenario analysis on portfolios.
    
    Coordinates:
    1. Computing baseline analytics
    2. Applying scenario to create modified portfolio
    3. Computing scenario analytics
    4. Comparing results
    
    Usage:
        engine = ScenarioEngine(db)
        scenario = ReweightScenario({"AAPL": 0.5})
        result = engine.run(portfolio, scenario)
    """
    
    def __init__(
        self,
        db: Session,
        analytics_engine: Optional[AnalyticsEngine] = None,
    ):
        """
        Initialize scenario engine.
        
        Args:
            db: Database session
            analytics_engine: Analytics engine (creates default if not provided)
        """
        self.db = db
        self.analytics = analytics_engine or AnalyticsEngine(db)
    
    def run(
        self,
        portfolio: Portfolio,
        scenario: Scenario,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> ScenarioResult:
        """
        Run scenario analysis.
        
        Args:
            portfolio: Portfolio to analyze
            scenario: Scenario to apply
            start_date: Analysis start date
            end_date: Analysis end date
            
        Returns:
            ScenarioResult comparing baseline to scenario
            
        Raises:
            ValueError: If scenario validation fails
        """
        # Extract current weights
        current_weights = self._extract_weights(portfolio)
        
        # Validate scenario
        errors = scenario.validate(current_weights)
        if errors:
            raise ValueError(f"Scenario validation failed: {'; '.join(errors)}")
        
        # Compute baseline analytics
        baseline = self.analytics.compute_portfolio_analytics(
            portfolio, start_date, end_date
        )
        
        # Apply scenario to get new weights
        asset_info = self._extract_asset_info(portfolio)
        new_weights = scenario.apply(current_weights, asset_info)
        
        # Create modified portfolio (in-memory, not persisted)
        modified_portfolio = self._create_modified_portfolio(
            portfolio, new_weights
        )
        
        # Compute scenario analytics
        scenario_analytics = self.analytics.compute_portfolio_analytics(
            modified_portfolio, start_date, end_date
        )
        
        # Compute differences
        return_diff = (
            scenario_analytics.returns.cumulative_return - 
            baseline.returns.cumulative_return
        )
        vol_diff = (
            scenario_analytics.risk.volatility - 
            baseline.risk.volatility
        )
        
        sharpe_diff = None
        if (baseline.risk.sharpe_ratio is not None and 
            scenario_analytics.risk.sharpe_ratio is not None):
            sharpe_diff = (
                scenario_analytics.risk.sharpe_ratio - 
                baseline.risk.sharpe_ratio
            )
        
        return ScenarioResult(
            scenario_name=scenario.description,
            scenario_type=scenario.scenario_type,
            baseline=baseline,
            scenario=scenario_analytics,
            return_difference=return_diff,
            volatility_difference=vol_diff,
            sharpe_difference=sharpe_diff,
        )
    
    def run_multiple(
        self,
        portfolio: Portfolio,
        scenarios: list[Scenario],
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> list[ScenarioResult]:
        """
        Run multiple scenarios and return all results.
        
        Useful for comparing different rebalancing strategies.
        
        Args:
            portfolio: Portfolio to analyze
            scenarios: List of scenarios to run
            start_date: Analysis start date
            end_date: Analysis end date
            
        Returns:
            List of ScenarioResult for each scenario
        """
        results = []
        
        # Compute baseline once
        baseline = self.analytics.compute_portfolio_analytics(
            portfolio, start_date, end_date
        )
        
        current_weights = self._extract_weights(portfolio)
        asset_info = self._extract_asset_info(portfolio)
        
        for scenario in scenarios:
            errors = scenario.validate(current_weights)
            if errors:
                continue  # Skip invalid scenarios
            
            new_weights = scenario.apply(current_weights, asset_info)
            modified = self._create_modified_portfolio(portfolio, new_weights)
            scenario_analytics = self.analytics.compute_portfolio_analytics(
                modified, start_date, end_date
            )
            
            return_diff = (
                scenario_analytics.returns.cumulative_return - 
                baseline.returns.cumulative_return
            )
            vol_diff = (
                scenario_analytics.risk.volatility - 
                baseline.risk.volatility
            )
            
            sharpe_diff = None
            if (baseline.risk.sharpe_ratio is not None and 
                scenario_analytics.risk.sharpe_ratio is not None):
                sharpe_diff = (
                    scenario_analytics.risk.sharpe_ratio - 
                    baseline.risk.sharpe_ratio
                )
            
            results.append(ScenarioResult(
                scenario_name=scenario.description,
                scenario_type=scenario.scenario_type,
                baseline=baseline,
                scenario=scenario_analytics,
                return_difference=return_diff,
                volatility_difference=vol_diff,
                sharpe_difference=sharpe_diff,
            ))
        
        return results
    
    def _extract_weights(self, portfolio: Portfolio) -> dict[str, float]:
        """Extract current weights from portfolio."""
        return {
            pp.position.asset.ticker: float(pp.weight)
            for pp in portfolio.portfolio_positions
        }
    
    def _extract_asset_info(self, portfolio: Portfolio) -> dict[str, Any]:
        """Extract asset information for scenario application."""
        info = {}
        for pp in portfolio.portfolio_positions:
            asset = pp.position.asset
            info[asset.ticker] = {
                "id": asset.id,
                "name": asset.name,
                "asset_class": asset.asset_class,
            }
        return info
    
    def _create_modified_portfolio(
        self,
        original: Portfolio,
        new_weights: dict[str, float],
    ) -> Portfolio:
        """
        Create in-memory modified portfolio with new weights.
        
        This creates a transient Portfolio object that is not persisted
        to the database. It reuses the original's positions but with
        modified weights.
        """
        # Create new portfolio object (not persisted)
        modified = Portfolio(
            id=original.id,  # Keep same ID for analytics loading
            name=f"{original.name} (Scenario)",
            description=original.description,
        )
        
        # Create new portfolio positions with modified weights
        modified.portfolio_positions = []
        
        for pp in original.portfolio_positions:
            ticker = pp.position.asset.ticker
            if ticker in new_weights and new_weights[ticker] > 0:
                new_pp = PortfolioPosition(
                    portfolio_id=original.id,
                    position_id=pp.position_id,
                    weight=new_weights[ticker],
                )
                # Preserve relationship references
                new_pp.position = pp.position
                modified.portfolio_positions.append(new_pp)
        
        return modified
