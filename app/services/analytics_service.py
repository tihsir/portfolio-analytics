"""
Analytics service for portfolio analytics operations.

Provides a high-level interface for computing analytics and running scenarios.
"""

from typing import Optional
from datetime import date
from sqlalchemy.orm import Session

from app.models import Portfolio
from app.analytics import AnalyticsEngine, PortfolioAnalytics
from app.analytics.scenarios import (
    ScenarioEngine,
    ScenarioResult,
    ReweightScenario,
    AddPositionScenario,
    RemovePositionScenario,
)
from app.services.portfolio_service import PortfolioService


class AnalyticsService:
    """
    Service for portfolio analytics operations.
    
    Provides simplified interface for:
    - Computing portfolio analytics
    - Running scenario analysis
    """
    
    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
        self.portfolio_service = PortfolioService(db)
        self.analytics_engine = AnalyticsEngine(db)
        self.scenario_engine = ScenarioEngine(db, self.analytics_engine)
    
    def get_portfolio_analytics(
        self,
        portfolio_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> Optional[PortfolioAnalytics]:
        """
        Compute analytics for a portfolio.
        
        Args:
            portfolio_id: Portfolio ID
            start_date: Analysis start date
            end_date: Analysis end date
            
        Returns:
            PortfolioAnalytics or None if portfolio not found
        """
        portfolio = self.portfolio_service.get(portfolio_id)
        if not portfolio:
            return None
        
        return self.analytics_engine.compute_portfolio_analytics(
            portfolio, start_date, end_date
        )
    
    def run_reweight_scenario(
        self,
        portfolio_id: int,
        new_weights: dict[str, float],
        normalize: bool = True,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> Optional[ScenarioResult]:
        """
        Run a reweighting scenario.
        
        Args:
            portfolio_id: Portfolio ID
            new_weights: New weights for positions (ticker -> weight)
            normalize: Whether to normalize weights to sum to 1
            start_date: Analysis start date
            end_date: Analysis end date
            
        Returns:
            ScenarioResult or None if portfolio not found
        """
        portfolio = self.portfolio_service.get(portfolio_id)
        if not portfolio:
            return None
        
        scenario = ReweightScenario(new_weights, normalize)
        return self.scenario_engine.run(portfolio, scenario, start_date, end_date)
    
    def run_add_position_scenario(
        self,
        portfolio_id: int,
        new_positions: dict[str, float],
        scale_existing: bool = True,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> Optional[ScenarioResult]:
        """
        Run an add position scenario.
        
        Args:
            portfolio_id: Portfolio ID
            new_positions: New positions to add (ticker -> weight)
            scale_existing: Whether to scale down existing positions
            start_date: Analysis start date
            end_date: Analysis end date
            
        Returns:
            ScenarioResult or None if portfolio not found
        """
        portfolio = self.portfolio_service.get(portfolio_id)
        if not portfolio:
            return None
        
        scenario = AddPositionScenario(new_positions, scale_existing)
        return self.scenario_engine.run(portfolio, scenario, start_date, end_date)
    
    def run_remove_position_scenario(
        self,
        portfolio_id: int,
        tickers: list[str],
        redistribute: bool = True,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> Optional[ScenarioResult]:
        """
        Run a remove position scenario.
        
        Args:
            portfolio_id: Portfolio ID
            tickers: Tickers of positions to remove
            redistribute: Whether to redistribute weight to remaining positions
            start_date: Analysis start date
            end_date: Analysis end date
            
        Returns:
            ScenarioResult or None if portfolio not found
        """
        portfolio = self.portfolio_service.get(portfolio_id)
        if not portfolio:
            return None
        
        scenario = RemovePositionScenario(tickers, redistribute)
        return self.scenario_engine.run(portfolio, scenario, start_date, end_date)
