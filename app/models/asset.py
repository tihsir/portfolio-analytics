import enum
from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship

from app.db.base import Base, TimestampMixin


class AssetClass(str, enum.Enum):
    EQUITY = "equity"
    FIXED_INCOME = "fixed_income"
    COMMODITY = "commodity"
    CURRENCY = "currency"
    REAL_ESTATE = "real_estate"
    ALTERNATIVE = "alternative"
    CASH = "cash"


class Asset(Base, TimestampMixin):
    __tablename__ = "assets"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    asset_class = Column(Enum(AssetClass), nullable=False, default=AssetClass.EQUITY, index=True)
    
    positions = relationship("Position", back_populates="asset", cascade="all, delete-orphan")
    price_history = relationship("TimeSeriesPrice", back_populates="asset", 
                                  cascade="all, delete-orphan", order_by="TimeSeriesPrice.date")
    
    def __repr__(self):
        return f"<Asset({self.ticker})>"
