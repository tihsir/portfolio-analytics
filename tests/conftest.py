import pytest
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.db.base import Base
from app.models import Asset, AssetClass, Portfolio, Position, PortfolioPosition, TimeSeriesPrice
from app.api.main import app
from app.db import get_db


# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def db_engine():
    """Create a test database engine."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a test database session."""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with overridden database dependency."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_assets(db_session):
    """Create sample assets for testing."""
    assets = [
        Asset(ticker="AAPL", name="Apple Inc.", asset_class=AssetClass.EQUITY),
        Asset(ticker="MSFT", name="Microsoft Corporation", asset_class=AssetClass.EQUITY),
        Asset(ticker="GOOGL", name="Alphabet Inc.", asset_class=AssetClass.EQUITY),
        Asset(ticker="BND", name="Vanguard Total Bond ETF", asset_class=AssetClass.FIXED_INCOME),
        Asset(ticker="GLD", name="SPDR Gold Shares", asset_class=AssetClass.COMMODITY),
    ]
    
    for asset in assets:
        db_session.add(asset)
    db_session.commit()
    
    for asset in assets:
        db_session.refresh(asset)
    
    return assets


@pytest.fixture
def sample_prices(db_session, sample_assets):
    """Generate sample price history for test assets."""
    prices = {}
    start_date = date(2024, 1, 1)
    
    # Generate 60 days of prices
    for asset in sample_assets:
        asset_prices = []
        current_price = 100.0
        
        for i in range(60):
            current_date = start_date + timedelta(days=i)
            
            # Skip weekends
            if current_date.weekday() < 5:
                # Simple price movement
                change = (i % 5 - 2) * 0.01  # Oscillating pattern
                current_price = current_price * (1 + change)
                
                ts_price = TimeSeriesPrice(
                    asset_id=asset.id,
                    date=current_date,
                    price=Decimal(str(round(current_price, 4))),
                )
                db_session.add(ts_price)
                asset_prices.append(ts_price)
        
        prices[asset.ticker] = asset_prices
    
    db_session.commit()
    return prices


@pytest.fixture
def sample_portfolio(db_session, sample_assets, sample_prices):
    """Create a sample portfolio with positions."""
    portfolio = Portfolio(
        name="Test Portfolio",
        description="A test portfolio for unit testing",
    )
    db_session.add(portfolio)
    db_session.flush()
    
    # Create positions with weights
    weights = [0.3, 0.25, 0.2, 0.15, 0.1]
    
    for asset, weight in zip(sample_assets, weights):
        position = Position(
            asset_id=asset.id,
            quantity=Decimal("100"),
            cost_basis=Decimal("95.00"),
        )
        db_session.add(position)
        db_session.flush()
        
        pp = PortfolioPosition(
            portfolio_id=portfolio.id,
            position_id=position.id,
            weight=Decimal(str(weight)),
        )
        db_session.add(pp)
    
    db_session.commit()
    db_session.refresh(portfolio)
    
    return portfolio


@pytest.fixture
def price_series():
    """Provide a simple price series for return calculations."""
    return [100.0, 102.0, 101.0, 105.0, 103.0, 108.0, 107.0, 110.0]


@pytest.fixture
def return_series():
    """Provide a simple return series for risk calculations."""
    return [0.02, -0.0098, 0.0396, -0.019, 0.0485, -0.0093, 0.028]
