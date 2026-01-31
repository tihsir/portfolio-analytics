from app.api.routes.portfolios import router as portfolios_router
from app.api.routes.assets import router as assets_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.scenarios import router as scenarios_router
from app.api.routes.data import router as data_router

__all__ = [
    "portfolios_router",
    "assets_router",
    "analytics_router",
    "scenarios_router",
    "data_router",
]
