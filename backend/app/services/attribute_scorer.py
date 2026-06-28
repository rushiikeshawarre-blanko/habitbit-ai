import logging
from typing import Dict, Any, List

from app.core.health_rules import HealthRulesConfig

logger = logging.getLogger(__name__)

class AttributeScorer:
    @staticmethod
    def check_condition(food_value: Any, operator: str, rule_value: Any) -> bool:
        if food_value is None:
            return False
        
        # Unknown/None values contribute no score, trigger no match
        food_val_str = str(food_value).strip().lower()
        if food_val_str in ["unknown", "none", "null", ""]:
            return False
            
        rule_val_str = str(rule_value).strip().lower()
        
        if operator == "equals":
            return food_val_str == rule_val_str
        elif operator == "contains":
            return rule_val_str in food_val_str
        elif operator == "greater_than":
            try:
                return float(food_value) > float(rule_value)
            except (ValueError, TypeError):
                return False
        elif operator == "less_than":
            try:
                return float(food_value) < float(rule_value)
            except (ValueError, TypeError):
                return False
        return False

    def score_attributes(self, food_attributes: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate descriptive and knowledge food attributes and compute dimension, attribute, and knowledge scores.
        """
        base_scores = HealthRulesConfig.get_base_scores()
        dimension_rules = HealthRulesConfig.get_dimension_rules()
        
        dimension_scores = {}
        positive_factors = []
        negative_factors = []
        applied_rules = []
        unknown_attributes = []
        
        attribute_scores = {}
        knowledge_scores = {}
        
        # Check for unknown or missing attributes
        expected_keys = [
            "protein_level", "carb_level", "fat_level", "fiber_level", 
            "sugar_level", "sodium_level", "cooking_method", "processing_level",
            "glycemic_load", "fat_quality", "fruit_vegetable_percentage",
            "beverage_type", "nova_group", "dietary_tags", "primary_ingredient", "secondary_ingredients"
        ]
        for key in expected_keys:
            val = food_attributes.get(key)
            if val is None or str(val).strip().lower() in ["unknown", "none", "null", ""]:
                unknown_attributes.append(key)
                
        # Calculate scores for each dimension
        for dim, base_score in base_scores.items():
            score_delta = 0
            rules_list = dimension_rules.get(dim, [])
            
            for rule in rules_list:
                attr = rule.get("attribute")
                op = rule.get("operator", "equals")
                rule_val = rule.get("value")
                points = rule.get("points", 0)
                factor = rule.get("factor")
                factor_type = rule.get("type")
                source = rule.get("source", "attribute")
                
                food_val = food_attributes.get(attr)
                
                if self.check_condition(food_val, op, rule_val):
                    score_delta += points
                    applied_rules.append({
                        "dimension": dim,
                        "attribute": attr,
                        "operator": op,
                        "value": str(rule_val),
                        "points": points,
                        "factor": factor,
                        "source": source
                    })
                    
                    # Accumulate individual points for explainability JSON
                    if source == "knowledge":
                        knowledge_scores[attr] = knowledge_scores.get(attr, 0) + points
                    else:
                        attribute_scores[attr] = attribute_scores.get(attr, 0) + points
                    
                    if factor:
                        if factor_type == "positive":
                            if factor not in positive_factors:
                                positive_factors.append(factor)
                        elif factor_type == "negative":
                            if factor not in negative_factors:
                                negative_factors.append(factor)
                                
            # Calculate final score for this dimension, clamped between 0 and 100
            final_dim_score = max(0, min(100, base_score + score_delta))
            dimension_scores[dim] = final_dim_score
            
        # Ensure all expected attributes have entries in scores dicts for complete explainability representation
        for key in expected_keys:
            if key in ["glycemic_load", "fat_quality", "fruit_vegetable_percentage", "beverage_type", "nova_group", "dietary_tags", "primary_ingredient", "secondary_ingredients"]:
                if key not in knowledge_scores:
                    knowledge_scores[key] = 0
            else:
                if key not in attribute_scores:
                    attribute_scores[key] = 0

        return {
            "dimension_scores": dimension_scores,
            "attribute_scores": attribute_scores,
            "knowledge_scores": knowledge_scores,
            "positive_factors": positive_factors,
            "negative_factors": negative_factors,
            "applied_rules": applied_rules,
            "unknown_attributes": unknown_attributes
        }
