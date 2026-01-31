"""
Data management endpoints.

Generate sample data for testing and development.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import SyntheticDataGenerator
from app.api.schemas import GenerateDataRequest, GenerateDataResponse

router = APIRouter(prefix="/data", tags=["data"])


@router.post("/generate", response_model=GenerateDataResponse, status_code=status.HTTP_201_CREATED)
def generate_sample_data(
    data: GenerateDataRequest,
    db: Session = Depends(get_db),
):
    """
    Generate sample data for testing.
    
    Creates:
    - Sample assets across multiple asset classes
    - Price history for the specified date range
    - Sample portfolios with positions
    
    This is useful for development and testing without needing
    real market data.
    
    WARNING: This will add data to the database. Use with caution
    in production environments.
    """
    generator = SyntheticDataGenerator(db)
    result = generator.generate_complete_sample_data(
        start_date=data.start_date,
        end_date=data.end_date,
    )
    
    return GenerateDataResponse(
        assets_created=len(result["assets"]),
        portfolios_created=len(result["portfolios"]),
        message=f"Successfully generated {len(result['assets'])} assets and {len(result['portfolios'])} portfolios",
    )
