from datetime import date
from decimal import Decimal
from sqlalchemy import Column, Integer, Date, Numeric, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship

from app.db.base import Base


class TimeSeriesPrice(Base):
    """Daily price data for assets"""
    __tablename__ = "time_series_prices"
    __table_args__ = (
        UniqueConstraint("asset_id", "date", name="uq_asset_date"),
        Index("ix_asset_date", "asset_id", "date"),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    price = Column(Numeric(precision=18, scale=4), nullable=False)
    
    asset = relationship("Asset", back_populates="price_history")
    
    def __repr__(self):
        return f"<Price({self.asset_id}, {self.date}: {self.price})>"
