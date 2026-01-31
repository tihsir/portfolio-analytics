"""
Scenario Analysis Module

Supports "what-if" analysis for portfolios:
- Reweighting positions
- Adding/removing positions
- Comparing baseline vs scenario results

Designed for extensibility - new scenario types can be added easily.
"""

from app.analytics.scenarios.base import Scenario, ScenarioResult
from app.analytics.scenarios.reweight import ReweightScenario
from app.analytics.scenarios.add_position import AddPositionScenario
from app.analytics.scenarios.remove_position import RemovePositionScenario
from app.analytics.scenarios.engine import ScenarioEngine

__all__ = [
    "Scenario",
    "ScenarioResult",
    "ReweightScenario",
    "AddPositionScenario",
    "RemovePositionScenario",
    "ScenarioEngine",
]
