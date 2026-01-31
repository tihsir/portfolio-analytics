"""
Asset service for asset and price data operations.

Handles asset creation and price history management.
"""

from typing import Optional
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models import Asset, AssetClass, TimeSeriesPrice


class AssetService:
    """
    Service for asset management operations.
    
    Provides business logic for:
    - Creating and retrieving assets
    - Managing price history
    """
    
    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
    
    def create(
        self,
        ticker: str,
        name: str,
        asset_class: AssetClass = AssetClass.EQUITY,
    ) -> Asset:
        """
        Create a new asset.
        
        Args:
            ticker: Trading symbol
            name: Full asset name
            asset_class: Asset classification
            
        Returns:
            Created Asset instance
        """
        asset = Asset(
            ticker=ticker.upper(),
            name=name,
            asset_class=asset_class,
        )
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        return asset
    
    def get_by_ticker(self, ticker: str) -> Optional[Asset]:
        """
        Get asset by ticker symbol.
        
        Args:
            ticker: Trading symbol
            
        Returns:
            Asset or None if not found
        """
        return (
            self.db.query(Asset)
            .filter(Asset.ticker == ticker.upper())
            .first()
        )
    
    def get_by_id(self, asset_id: int) -> Optional[Asset]:
        """
        Get asset by ID.
        
        Args:
            asset_id: Asset ID
            
        Returns:
            Asset or None if not found
        """
        return self.db.query(Asset).filter(Asset.id == asset_id).first()
    
    def list_all(self) -> list[Asset]:
        """List all assets."""
        return self.db.query(Asset).order_by(Asset.ticker).all()
    
    def add_price(
        self,
        asset_id: int,
        price_date: date,
        price: float,
    ) -> TimeSeriesPrice:
        """
        Add a price point for an asset.
        
        Args:
            asset_id: Asset ID
            price_date: Date for the price
            price: Closing price
            
        Returns:
            Created TimeSeriesPrice
        """
        ts_price = TimeSeriesPrice(
            asset_id=asset_id,
            date=price_date,
            price=Decimal(str(price)),
        )
        self.db.add(ts_price)
        self.db.commit()
        self.db.refresh(ts_price)
        return ts_price
    
    def add_prices_bulk(
        self,
        asset_id: int,
        prices: list[tuple[date, float]],
    ) -> int:
        """
        Add multiple price points for an asset.
        
        Args:
            asset_id: Asset ID
            prices: List of (date, price) tuples
            
        Returns:
            Number of prices added
        """
        ts_prices = [
            TimeSeriesPrice(
                asset_id=asset_id,
                date=d,
                price=Decimal(str(p)),
            )
            for d, p in prices
        ]
        self.db.add_all(ts_prices)
        self.db.commit()
        return len(ts_prices)
    
    def get_price_history(
        self,
        asset_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> list[TimeSeriesPrice]:
        """
        Get price history for an asset.
        
        Args:
            asset_id: Asset ID
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            List of TimeSeriesPrice ordered by date
        """
        query = (
            self.db.query(TimeSeriesPrice)
            .filter(TimeSeriesPrice.asset_id == asset_id)
        )
        
        if start_date:
            query = query.filter(TimeSeriesPrice.date >= start_date)
        if end_date:
            query = query.filter(TimeSeriesPrice.date <= end_date)
        
        return query.order_by(TimeSeriesPrice.date).all()
    
    def get_latest_price(self, asset_id: int) -> Optional[float]:
        """
        Get the most recent price for an asset.
        
        Args:
            asset_id: Asset ID
            
        Returns:
            Latest price or None if no prices exist
        """
        price = (
            self.db.query(TimeSeriesPrice)
            .filter(TimeSeriesPrice.asset_id == asset_id)
            .order_by(TimeSeriesPrice.date.desc())
            .first()
        )
        return float(price.price) if price else None
    
    def get_latest_prices(self, asset_ids: list[int]) -> dict[int, float]:
        """
        Get latest prices for multiple assets.
        
        Args:
            asset_ids: List of asset IDs
            
        Returns:
            Dict mapping asset_id to latest price
        """
        result = {}
        for asset_id in asset_ids:
            price = self.get_latest_price(asset_id)
            if price is not None:
                result[asset_id] = price
        return result
