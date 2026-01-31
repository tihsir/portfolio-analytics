"""
Asset management endpoints.

CRUD operations for assets and price data.
"""

from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import AssetService
from app.api.schemas import AssetCreate, AssetResponse

router = APIRouter(prefix="/assets", tags=["assets"])


@router.post("/", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
    data: AssetCreate,
    db: Session = Depends(get_db),
):
    """
    Create a new asset.
    
    Returns the created asset with its assigned ID.
    """
    service = AssetService(db)
    
    # Check if ticker already exists
    existing = service.get_by_ticker(data.ticker)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Asset with ticker {data.ticker} already exists",
        )
    
    asset = service.create(
        ticker=data.ticker,
        name=data.name,
        asset_class=data.asset_class,
    )
    return asset


@router.get("/", response_model=list[AssetResponse])
def list_assets(db: Session = Depends(get_db)):
    """
    List all assets.
    
    Returns all assets sorted by ticker.
    """
    service = AssetService(db)
    return service.list_all()


@router.get("/{ticker}", response_model=AssetResponse)
def get_asset(
    ticker: str,
    db: Session = Depends(get_db),
):
    """
    Get asset by ticker symbol.
    """
    service = AssetService(db)
    asset = service.get_by_ticker(ticker)
    
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset {ticker} not found",
        )
    
    return asset


@router.get("/{ticker}/prices")
def get_asset_prices(
    ticker: str,
    start_date: Optional[date] = Query(None, description="Start date filter"),
    end_date: Optional[date] = Query(None, description="End date filter"),
    db: Session = Depends(get_db),
):
    """
    Get price history for an asset.
    
    Returns a list of date/price pairs ordered chronologically.
    """
    service = AssetService(db)
    asset = service.get_by_ticker(ticker)
    
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset {ticker} not found",
        )
    
    prices = service.get_price_history(asset.id, start_date, end_date)
    
    return {
        "ticker": ticker,
        "prices": [
            {"date": p.date.isoformat(), "price": float(p.price)}
            for p in prices
        ],
        "count": len(prices),
    }


@router.get("/{ticker}/price/latest")
def get_latest_price(
    ticker: str,
    db: Session = Depends(get_db),
):
    """
    Get the most recent price for an asset.
    """
    service = AssetService(db)
    asset = service.get_by_ticker(ticker)
    
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset {ticker} not found",
        )
    
    price = service.get_latest_price(asset.id)
    
    if price is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No price data for {ticker}",
        )
    
    return {
        "ticker": ticker,
        "price": price,
    }
