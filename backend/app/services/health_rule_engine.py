import logging
from typing import Dict, Any

from app.core.health_rules import HealthRulesConfig
from app.services.food_knowledge_resolver import FoodKnowledgeResolver
from app.services.attribute_scorer import AttributeScorer
from app.services.rule_constraint_engine import RuleConstraintEngine
from app.services.category_resolver import CategoryResolver

logger = logging.getLogger(__name__)

class HealthRuleEngine:
    def __init__(self):
        self.knowledge_resolver = FoodKnowledgeResolver()
        self.scorer = AttributeScorer()
        self.constraint_engine = RuleConstraintEngine()
        self.resolver = CategoryResolver()

    def evaluate_health(self, food_attributes: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate descriptive and knowledge food attributes.
        Returns a dictionary structure conforming to HealthClassification.
        """
        current_enrichment_ver = self.knowledge_resolver.enrichment_version
        
        # Check if record needs food knowledge enrichment
        has_current_enrichment = (
            food_attributes.get("food_group") is not None and
            food_attributes.get("enrichment_version") == current_enrichment_ver
        )
        
        if not has_current_enrichment:
            enriched_fields = self.knowledge_resolver.enrich_food(food_attributes)
            attributes_to_score = food_attributes.copy()
            attributes_to_score.update(enriched_fields)
        else:
            attributes_to_score = food_attributes

        # Stage 1: Attribute Scorer
        scorer_output = self.scorer.score_attributes(attributes_to_score)
        
        # Stage 2: Rule Constraint Engine
        matched_constraints = self.constraint_engine.evaluate_constraints(attributes_to_score)
        
        # Stage 3: Category Resolver
        final_resolver = self.resolver.resolve_category(
            scorer_output["dimension_scores"], 
            matched_constraints
        )
        
        cat_str = final_resolver["health_category"].value if hasattr(final_resolver["health_category"], "value") else str(final_resolver["health_category"])
        
        # Construct the production-grade explainability JSON structure
        health_reason = {
            # Sprint 4C new keys
            "score_breakdown": scorer_output["dimension_scores"],
            "attribute_scores": scorer_output["attribute_scores"],
            "knowledge_scores": scorer_output["knowledge_scores"],
            "applied_rules": scorer_output["applied_rules"],
            "constraint_overrides": final_resolver["applied_overrides"],
            "knowledge_source": attributes_to_score.get("knowledge_source"),
            "knowledge_confidence": float(attributes_to_score.get("knowledge_confidence", 0.30)),
            "knowledge_trace": attributes_to_score.get("knowledge_trace", ""),
            "rule_version": HealthRulesConfig.get_rule_version(),
            "knowledge_version": attributes_to_score.get("enrichment_version"),
            "scoring_version": HealthRulesConfig.get_scoring_version(),
            
            # Backward compatibility keys for Sprint 4B
            "score": final_resolver["health_score"],
            "dimension_scores": scorer_output["dimension_scores"],
            "unknown_attributes": scorer_output["unknown_attributes"],
            "applied_overrides": final_resolver["applied_overrides"],
            "positive_factors": scorer_output["positive_factors"],
            "negative_factors": scorer_output["negative_factors"],
            "health_category": cat_str
        }
        
        return {
            "health_category": final_resolver["health_category"],
            "health_score": final_resolver["health_score"],
            "health_reason": health_reason,
            "positive_factors": scorer_output["positive_factors"],
            "negative_factors": scorer_output["negative_factors"],
            "rule_version": HealthRulesConfig.get_rule_version(),
            "scoring_version": HealthRulesConfig.get_scoring_version(),
            
            # Return enriched knowledge attributes for downstream persistence
            "food_group": attributes_to_score.get("food_group"),
            "glycemic_load": attributes_to_score.get("glycemic_load"),
            "fat_quality": attributes_to_score.get("fat_quality"),
            "fruit_vegetable_percentage": attributes_to_score.get("fruit_vegetable_percentage", 0),
            "beverage_type": attributes_to_score.get("beverage_type"),
            "nova_group": attributes_to_score.get("nova_group", 1),
            "enrichment_version": attributes_to_score.get("enrichment_version"),
            
            # Principled resolver fields
            "knowledge_source": attributes_to_score.get("knowledge_source"),
            "knowledge_confidence": attributes_to_score.get("knowledge_confidence"),
            "dietary_tags": attributes_to_score.get("dietary_tags", []),
            "primary_ingredient": attributes_to_score.get("primary_ingredient"),
            "secondary_ingredients": attributes_to_score.get("secondary_ingredients", []),
            "cuisine": attributes_to_score.get("cuisine"),
            "meal_type": attributes_to_score.get("meal_type")
        }
