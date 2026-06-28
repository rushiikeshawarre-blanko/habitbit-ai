from typing import Dict, Any, List
from app.core.health_rules import HealthRulesConfig
from app.services.attribute_scorer import AttributeScorer

class RuleConstraintEngine:
    def evaluate_constraints(self, food_attributes: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Evaluate business rules and constraints based on multi-condition sets.
        Returns a list of matched constraints that apply overrides.
        """
        constraints = HealthRulesConfig.get_constraints()
        matched_constraints = []
        
        for constraint in constraints:
            conditions = constraint.get("conditions", [])
            if not conditions:
                continue
                
            all_conditions_match = True
            for condition in conditions:
                attr = condition.get("attribute")
                op = condition.get("operator", "equals")
                rule_val = condition.get("value")
                
                food_val = food_attributes.get(attr)
                
                if not AttributeScorer.check_condition(food_val, op, rule_val):
                    all_conditions_match = False
                    break
                    
            if all_conditions_match:
                matched_constraints.append({
                    "max_health_category": constraint.get("max_health_category"),
                    "reason": constraint.get("reason", "Constraint condition met")
                })
                
        return matched_constraints
