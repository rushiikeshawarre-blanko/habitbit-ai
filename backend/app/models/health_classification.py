from pydantic import BaseModel
from typing import List, Dict, Any
from app.core.enums import HealthCategory

class HealthClassification(BaseModel):
    health_category: HealthCategory
    health_score: int
    health_reason: Dict[str, Any]  # Stores structured JSON explainability
    positive_factors: List[str]
    negative_factors: List[str]
    rule_version: str
    scoring_version: str
