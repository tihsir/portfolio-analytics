"""
Main analytics engine that orchestrates all calculations.

This is the primary entry point for computing portfolio analytics.
It coordinates the individual calculators and aggregates results.
"""

from datetime import date
from typing import Optional
from sqlalchemy.orm import Session

from app.models import Portfolio, TimeSeriesPrice
from app.analytics.results import PortfolioAnalytics, ReturnMetrics, RiskMetrics
from app.analytics.returns import ReturnsCalculator
from app.analytics.risk import RiskCalculator
from app.analytics.exposure import ExposureCalculator
from app.analytics.contribution import ContributionCalculator


class AnalyticsEngine:
    """
    Orchestrates portfolio analytics computation.
    
    Coordinates the individual calculators to produce a complete
    analytics report for a portfolio.
    
    Usage:
        engine = AnalyticsEngine(db_session)
        result = engine.compute_portfolio_analytics(portfolio_id)
    
    Design Notes:
        - Calculators are injected for testability
        - Database session is required for loading price history
        - Results are structured Pydantic models for easy serialization
    """
    
    def __init__(
        self,
        db: Session,
        returns_calculator: Optional[ReturnsCalculator] = None,
        risk_calculator: Optional[RiskCalculator] = None,
        exposure_calculator: Optional[ExposureCalculator] = None,
        contribution_calculator: Optional[ContributionCalculator] = None,
    ):
        """
        Initialize analytics engine.
        
        Args:
            db: SQLAlchemy session for database queries
            returns_calculator: Custom returns calculator (or use default)
            risk_calculator: Custom risk calculator (or use default)
            exposure_calculator: Custom exposure calculator (or use default)
            contribution_calculator: Custom contribution calculator (or use default)
        """
        self.db = db
        self.returns_calc = returns_calculator or ReturnsCalculator()
        self.risk_calc = risk_calculator or RiskCalculator()
        self.exposure_calc = exposure_calculator or ExposureCalculator()
        self.contribution_calc = contribution_calculator or ContributionCalculator()
    
    def compute_portfolio_analytics(
        self,
        portfolio: Portfolio,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> PortfolioAnalytics:
        """
        Compute complete analytics for a portfolio.
        
        Args:
            portfolio: Portfolio ORM object with positions loaded
            start_date: Start of analysis period (defaults to earliest data)
            end_date: End of analysis period (defaults to latest data)
            
        Returns:
            PortfolioAnalytics with all metrics
        """
        # Get price data for all assets in portfolio
        asset_prices = self._load_price_data(portfolio, start_date, end_date)
        
        if not asset_prices:
            # No price data - return empty analytics
            return PortfolioAnalytics(
                portfolio_id=portfolio.id,
                portfolio_name=portfolio.name,
                returns=ReturnMetrics(),
                risk=RiskMetrics(),
                exposure=self.exposure_calc.compute(portfolio, {}),
                contribution=self.contribution_calc.compute([]),
            )
        
        # Determine actual date range from data
        all_dates = set()
        for prices in asset_prices.values():
            all_dates.update(prices.keys())
        sorted_dates = sorted(all_dates)
        actual_start = sorted_dates[0] if sorted_dates else None
        actual_end = sorted_dates[-1] if sorted_dates else None
        
        # Compute asset-level returns
        asset_returns_data = {}
        for ticker, prices_by_date in asset_prices.items():
            dates = sorted(prices_by_date.keys())
            prices = [prices_by_date[d] for d in dates]
            if len(prices) >= 2:
                returns_result = self.returns_calc.compute(prices, dates)
                asset_returns_data[ticker] = {
                    "daily_returns": returns_result.daily_returns,
                    "cumulative_return": returns_result.cumulative_return,
                }
        
        # Get weights from portfolio positions
        weights = {}
        asset_names = {}
        for pp in portfolio.portfolio_positions:
            ticker = pp.position.asset.ticker
            weights[ticker] = float(pp.weight)
            asset_names[ticker] = pp.position.asset.name
        
        # Compute portfolio-level returns (weighted sum)
        portfolio_daily_returns = self._compute_portfolio_returns(
            asset_returns_data, weights, sorted_dates
        )
        
        # Compute return metrics
        returns = self.returns_calc.compute(
            prices=self._cumulative_to_prices(portfolio_daily_returns),
            dates=sorted_dates[1:] if len(sorted_dates) > 1 else None,
        )
        # Override with actual dates
        returns.start_date = actual_start
        returns.end_date = actual_end
        
        # Compute risk metrics
        risk = self.risk_calc.compute(
            daily_returns=portfolio_daily_returns,
            annualized_return=returns.annualized_return,
        )
        
        # Get current prices (latest in the series)
        current_prices = {}
        for ticker, prices_by_date in asset_prices.items():
            if prices_by_date:
                latest_date = max(prices_by_date.keys())
                current_prices[ticker] = prices_by_date[latest_date]
        
        # Compute exposure
        exposure = self.exposure_calc.compute(portfolio, current_prices)
        
        # Compute contribution
        asset_cumulative_returns = {
            ticker: data.get("cumulative_return", 0.0)
            for ticker, data in asset_returns_data.items()
        }
        contribution = self.contribution_calc.compute_from_returns(
            asset_returns=asset_cumulative_returns,
            weights=weights,
            asset_names=asset_names,
            start_date=actual_start,
            end_date=actual_end,
        )
        
        return PortfolioAnalytics(
            portfolio_id=portfolio.id,
            portfolio_name=portfolio.name,
            returns=returns,
            risk=risk,
            exposure=exposure,
            contribution=contribution,
        )
    
    def _load_price_data(
        self,
        portfolio: Portfolio,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> dict[str, dict[date, float]]:
        """
        Load price history for all assets in portfolio.
        
        Returns:
            Dict mapping ticker to {date: price} dict
        """
        result = {}
        
        for pp in portfolio.portfolio_positions:
            asset = pp.position.asset
            
            # Query price history
            query = self.db.query(TimeSeriesPrice).filter(
                TimeSeriesPrice.asset_id == asset.id
            )
            
            if start_date:
                query = query.filter(TimeSeriesPrice.date >= start_date)
            if end_date:
                query = query.filter(TimeSeriesPrice.date <= end_date)
            
            query = query.order_by(TimeSeriesPrice.date)
            
            prices_by_date = {
                price.date: float(price.price)
                for price in query.all()
            }
            
            if prices_by_date:
                result[asset.ticker] = prices_by_date
        
        return result
    
    def _compute_portfolio_returns(
        self,
        asset_returns_data: dict[str, dict],
        weights: dict[str, float],
        dates: list[date],
    ) -> list[float]:
        """
        Compute portfolio daily returns from asset returns and weights.
        """
        if not dates or len(dates) < 2:
            return []
        
        # Number of return periods (one less than dates)
        n_periods = len(dates) - 1
        portfolio_returns = [0.0] * n_periods
        
        # Sum weighted returns
        for ticker, weight in weights.items():
            if ticker not in asset_returns_data:
                continue
            
            asset_daily = asset_returns_data[ticker].get("daily_returns", [])
            
            # Align lengths (some assets may have fewer data points)
            for i, ret in enumerate(asset_daily[:n_periods]):
                portfolio_returns[i] += weight * ret
        
        return portfolio_returns
    
    def _cumulative_to_prices(self, returns: list[float]) -> list[float]:
        """
        Convert return series to price series (starting at 100).
        
        Used to convert portfolio returns back to prices for
        the returns calculator.
        """
        if not returns:
            return [100.0]
        
        prices = [100.0]
        for ret in returns:
            prices.append(prices[-1] * (1 + ret))
        
        return prices
