import logging
from typing import Dict, Any, List
from app.core.enums import HealthCategory
from app.core.health_rules import HealthRulesConfig

logger = logging.getLogger(__name__)

class CategoryResolver:
    CATEGORY_HIERARCHY = {
        HealthCategory.HEALTHY: 3,
        HealthCategory.MODERATELY_HEALTHY: 2,
        HealthCategory.JUNK_FOOD: 1,
        HealthCategory.SUPER_JUNK_FOOD: 0
    }
    
    # Reverse mapping for string inputs
    STR_TO_ENUM = {
        "healthy": HealthCategory.HEALTHY,
        "moderately healthy": HealthCategory.MODERATELY_HEALTHY,
        "junk food": HealthCategory.JUNK_FOOD,
        "super junk food": HealthCategory.SUPER_JUNK_FOOD
    }

    def resolve_category(
        self, 
        dimension_scores: Dict[str, int], 
        matched_constraints: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Combine weighted dimension scores, apply constraints, and resolve the final health category.
        """
        weights = HealthRulesConfig.get_weights()
        thresholds = HealthRulesConfig.get_category_thresholds()
        
        # Calculate raw overall score
        raw_score = 0.0
        for dim, score in dimension_scores.items():
            weight = weights.get(dim, 0.0)
            raw_score += weight * score
            
        overall_score = int(round(raw_score))
        overall_score = max(0, min(100, overall_score))
        
        # Map score to category tier
        resolved_category = HealthCategory.SUPER_JUNK_FOOD
        if overall_score >= thresholds.get("Healthy", 80):
            resolved_category = HealthCategory.HEALTHY
        elif overall_score >= thresholds.get("Moderately Healthy", 50):
            resolved_category = HealthCategory.MODERATELY_HEALTHY
        elif overall_score >= thresholds.get("Junk Food", 25):
            resolved_category = HealthCategory.JUNK_FOOD
            
        # Apply overrides from constraints
        applied_overrides = []
        if matched_constraints:
            lowest_max_tier = 99
            lowest_max_enum = None
            
            for constraint in matched_constraints:
                max_cat_str = constraint.get("max_health_category", "").strip().lower()
                max_cat_enum = self.STR_TO_ENUM.get(max_cat_str)
                
                if max_cat_enum:
                    tier = self.CATEGORY_HIERARCHY[max_cat_enum]
                    if tier < lowest_max_tier:
                        lowest_max_tier = tier
                        lowest_max_enum = max_cat_enum
                        
            if lowest_max_enum:
                current_tier = self.CATEGORY_HIERARCHY[resolved_category]
                if current_tier > lowest_max_tier:
                    logger.info(
                        f"Health category override applied! Capping category from "
                        f"'{resolved_category.value}' to '{lowest_max_enum.value}'"
                    )
                    resolved_category = lowest_max_enum
                    
                    # Clip score to match capped category maximums
                    if resolved_category == HealthCategory.JUNK_FOOD:
                        overall_score = min(overall_score, thresholds.get("Junk Food", 25) + 24) # e.g. 49 max
                    elif resolved_category == HealthCategory.MODERATELY_HEALTHY:
                        overall_score = min(overall_score, thresholds.get("Moderately Healthy", 50) + 29) # e.g. 79 max
                    elif resolved_category == HealthCategory.SUPER_JUNK_FOOD:
                        overall_score = min(overall_score, thresholds.get("Junk Food", 25) - 1) # e.g. 24 max
                        
                    for c in matched_constraints:
                        applied_overrides.append(c.get("reason", "Constraint override"))
                        
        return {
            "health_category": resolved_category,
            "health_score": overall_score,
            "applied_overrides": applied_overrides
        }
