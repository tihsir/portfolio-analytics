"""
Synthetic data generator for testing and development.

Generates realistic portfolio, asset, and price data without
requiring external data sources.
"""

from datetime import date, timedelta
from decimal import Decimal
import random
import math
from sqlalchemy.orm import Session

from app.models import Asset, AssetClass, Portfolio, Position, PortfolioPosition, TimeSeriesPrice


class SyntheticDataGenerator:
    """
    Generates synthetic financial data for testing.
    
    Creates:
    - Assets with realistic characteristics
    - Price time series with random walks
    - Sample portfolios with positions
    
    The generated data exhibits realistic properties:
    - Prices follow geometric Brownian motion
    - Different asset classes have different volatility profiles
    - Portfolios have diversified allocations
    
    Usage:
        generator = SyntheticDataGenerator(db)
        generator.generate_sample_universe()
        generator.generate_sample_portfolio("Test Portfolio")
    """
    
    # Sample assets by class
    SAMPLE_ASSETS = {
        AssetClass.EQUITY: [
            ("AAPL", "Apple Inc."),
            ("MSFT", "Microsoft Corporation"),
            ("GOOGL", "Alphabet Inc."),
            ("AMZN", "Amazon.com Inc."),
            ("META", "Meta Platforms Inc."),
            ("NVDA", "NVIDIA Corporation"),
            ("JPM", "JPMorgan Chase & Co."),
            ("V", "Visa Inc."),
        ],
        AssetClass.FIXED_INCOME: [
            ("BND", "Vanguard Total Bond ETF"),
            ("AGG", "iShares Core U.S. Aggregate Bond ETF"),
            ("TLT", "iShares 20+ Year Treasury Bond ETF"),
        ],
        AssetClass.COMMODITY: [
            ("GLD", "SPDR Gold Shares"),
            ("SLV", "iShares Silver Trust"),
            ("USO", "United States Oil Fund"),
        ],
        AssetClass.REAL_ESTATE: [
            ("VNQ", "Vanguard Real Estate ETF"),
            ("IYR", "iShares U.S. Real Estate ETF"),
        ],
    }
    
    # Volatility profiles by asset class (annualized)
    VOLATILITY_PROFILES = {
        AssetClass.EQUITY: (0.15, 0.35),        # 15-35% annual vol
        AssetClass.FIXED_INCOME: (0.03, 0.10),  # 3-10% annual vol
        AssetClass.COMMODITY: (0.15, 0.40),     # 15-40% annual vol
        AssetClass.REAL_ESTATE: (0.12, 0.25),   # 12-25% annual vol
        AssetClass.CURRENCY: (0.05, 0.15),      # 5-15% annual vol
        AssetClass.ALTERNATIVE: (0.10, 0.30),   # 10-30% annual vol
        AssetClass.CASH: (0.00, 0.01),          # ~0% vol
    }
    
    # Expected returns by asset class (annualized)
    EXPECTED_RETURNS = {
        AssetClass.EQUITY: (0.06, 0.12),        # 6-12% annual return
        AssetClass.FIXED_INCOME: (0.02, 0.05),  # 2-5% annual return
        AssetClass.COMMODITY: (-0.02, 0.05),    # -2% to 5% annual return
        AssetClass.REAL_ESTATE: (0.04, 0.10),   # 4-10% annual return
        AssetClass.CURRENCY: (-0.02, 0.02),     # -2% to 2% annual return
        AssetClass.ALTERNATIVE: (0.05, 0.15),   # 5-15% annual return
        AssetClass.CASH: (0.01, 0.03),          # 1-3% annual return
    }
    
    def __init__(self, db: Session, seed: int = 42):
        """
        Initialize generator.
        
        Args:
            db: Database session
            seed: Random seed for reproducibility
        """
        self.db = db
        self.random = random.Random(seed)
    
    def generate_sample_universe(self) -> list[Asset]:
        """
        Generate sample assets from all asset classes.
        
        Returns:
            List of created Asset objects
        """
        assets = []
        
        for asset_class, asset_list in self.SAMPLE_ASSETS.items():
            for ticker, name in asset_list:
                asset = Asset(
                    ticker=ticker,
                    name=name,
                    asset_class=asset_class,
                )
                self.db.add(asset)
                assets.append(asset)
        
        self.db.commit()
        
        # Refresh to get IDs
        for asset in assets:
            self.db.refresh(asset)
        
        return assets
    
    def generate_price_history(
        self,
        asset: Asset,
        start_date: date,
        end_date: date,
        initial_price: float = 100.0,
    ) -> list[TimeSeriesPrice]:
        """
        Generate synthetic price history using geometric Brownian motion.
        
        Args:
            asset: Asset to generate prices for
            start_date: Start date
            end_date: End date
            initial_price: Starting price
            
        Returns:
            List of created TimeSeriesPrice objects
        """
        # Get volatility and drift for this asset class
        vol_min, vol_max = self.VOLATILITY_PROFILES.get(
            asset.asset_class, (0.15, 0.25)
        )
        ret_min, ret_max = self.EXPECTED_RETURNS.get(
            asset.asset_class, (0.05, 0.10)
        )
        
        # Random parameters within range for this specific asset
        annual_vol = self.random.uniform(vol_min, vol_max)
        annual_drift = self.random.uniform(ret_min, ret_max)
        
        # Convert to daily parameters
        daily_vol = annual_vol / math.sqrt(252)
        daily_drift = annual_drift / 252
        
        # Generate prices
        prices = []
        current_price = initial_price
        current_date = start_date
        
        while current_date <= end_date:
            # Skip weekends
            if current_date.weekday() < 5:
                # Geometric Brownian motion step
                random_shock = self.random.gauss(0, 1)
                daily_return = daily_drift + daily_vol * random_shock
                current_price = current_price * math.exp(daily_return)
                
                # Ensure price stays positive and reasonable
                current_price = max(current_price, 1.0)
                
                ts_price = TimeSeriesPrice(
                    asset_id=asset.id,
                    date=current_date,
                    price=Decimal(str(round(current_price, 4))),
                )
                prices.append(ts_price)
            
            current_date += timedelta(days=1)
        
        self.db.add_all(prices)
        self.db.commit()
        
        return prices
    
    def generate_all_price_histories(
        self,
        assets: list[Asset],
        start_date: date,
        end_date: date,
    ) -> dict[str, list[TimeSeriesPrice]]:
        """
        Generate price histories for all assets.
        
        Args:
            assets: List of assets
            start_date: Start date
            end_date: End date
            
        Returns:
            Dict mapping ticker to price list
        """
        result = {}
        
        # Vary initial prices by asset class
        initial_prices = {
            AssetClass.EQUITY: (50.0, 500.0),
            AssetClass.FIXED_INCOME: (80.0, 120.0),
            AssetClass.COMMODITY: (50.0, 200.0),
            AssetClass.REAL_ESTATE: (60.0, 150.0),
        }
        
        for asset in assets:
            price_range = initial_prices.get(asset.asset_class, (50.0, 150.0))
            initial_price = self.random.uniform(*price_range)
            
            prices = self.generate_price_history(
                asset, start_date, end_date, initial_price
            )
            result[asset.ticker] = prices
        
        return result
    
    def generate_sample_portfolio(
        self,
        name: str,
        assets: list[Asset],
        num_positions: int = 5,
    ) -> Portfolio:
        """
        Generate a sample portfolio with random positions.
        
        Args:
            name: Portfolio name
            assets: Available assets to choose from
            num_positions: Number of positions to include
            
        Returns:
            Created Portfolio with positions
        """
        # Create portfolio
        portfolio = Portfolio(
            name=name,
            description=f"Sample portfolio with {num_positions} positions",
        )
        self.db.add(portfolio)
        self.db.flush()
        
        # Select random assets
        selected = self.random.sample(assets, min(num_positions, len(assets)))
        
        # Generate random weights (normalized to sum to 1)
        raw_weights = [self.random.random() for _ in selected]
        total = sum(raw_weights)
        weights = [w / total for w in raw_weights]
        
        # Create positions
        for asset, weight in zip(selected, weights):
            # Random quantity and cost basis
            quantity = self.random.uniform(10, 1000)
            
            # Get a price for cost basis (use 100 as default)
            cost_basis = self.random.uniform(50, 200)
            
            position = Position(
                asset_id=asset.id,
                quantity=Decimal(str(round(quantity, 4))),
                cost_basis=Decimal(str(round(cost_basis, 4))),
            )
            self.db.add(position)
            self.db.flush()
            
            pp = PortfolioPosition(
                portfolio_id=portfolio.id,
                position_id=position.id,
                weight=Decimal(str(round(weight, 6))),
            )
            self.db.add(pp)
        
        self.db.commit()
        self.db.refresh(portfolio)
        
        return portfolio
    
    def generate_complete_sample_data(
        self,
        start_date: date,
        end_date: date,
    ) -> dict:
        """
        Generate a complete sample dataset.
        
        Creates assets, price histories, and sample portfolios
        for testing and development.
        
        Args:
            start_date: Price history start date
            end_date: Price history end date
            
        Returns:
            Dict with 'assets', 'portfolios' keys
        """
        # Generate assets
        assets = self.generate_sample_universe()
        
        # Generate price histories
        self.generate_all_price_histories(assets, start_date, end_date)
        
        # Generate sample portfolios
        portfolios = [
            self.generate_sample_portfolio(
                "Growth Portfolio",
                [a for a in assets if a.asset_class == AssetClass.EQUITY],
                num_positions=5,
            ),
            self.generate_sample_portfolio(
                "Balanced Portfolio",
                assets,
                num_positions=8,
            ),
            self.generate_sample_portfolio(
                "Conservative Portfolio",
                [a for a in assets if a.asset_class in 
                 (AssetClass.FIXED_INCOME, AssetClass.EQUITY, AssetClass.REAL_ESTATE)],
                num_positions=4,
            ),
        ]
        
        return {
            "assets": assets,
            "portfolios": portfolios,
        }
