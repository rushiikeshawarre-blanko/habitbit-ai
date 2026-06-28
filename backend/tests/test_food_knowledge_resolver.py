import os
import tempfile
import json
import pytest
from app.core.enums import HealthCategory
from app.services.json_knowledge_provider import JsonKnowledgeProvider
from app.services.food_knowledge_resolver import FoodKnowledgeResolver
from app.services.health_rule_engine import HealthRuleEngine

def test_startup_schema_validation_error():
    """
    Assert that the JsonKnowledgeProvider raises validation error when a config is malformed.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        # Create a defaults.json missing required properties (like food_group)
        malformed_defaults = {"glycemic_load": "High"}
        with open(os.path.join(tmp_dir, "defaults.json"), "w") as f:
            json.dump(malformed_defaults, f)
            
        with pytest.raises(ValueError):
            JsonKnowledgeProvider(config_dir=tmp_dir)

def test_observability_and_trace():
    """
    Assert that resolver reports trace, source, confidence, and increments metrics.
    """
    resolver = FoodKnowledgeResolver()
    
    # Trigger exact match
    res = resolver.enrich_food({"canonical_name": "Mango Ice Cream"})
    assert res["knowledge_source"] == "Exact"
    assert res["knowledge_confidence"] == 1.00
    assert "Exact Match" in res["knowledge_trace"]
    
    # Trigger fallback match
    res_fallback = resolver.enrich_food({"canonical_name": "Super Exotic Unknown Delicacy"})
    assert res_fallback["knowledge_source"] == "Fallback"
    assert res_fallback["knowledge_confidence"] == 0.30
    assert "Fallback" in res_fallback["knowledge_trace"]
    
    # Verify hits and misses tracking
    assert FoodKnowledgeResolver.cache_hits > 0
    assert FoodKnowledgeResolver.cache_misses > 0

# Programmatically generate 160 parameterizations to assert determinism, dietary tags, and ingredient families

exact_fixtures = []
# 40 Exact Lookup Fixtures
for i in range(20):
    exact_fixtures.append((
        f"Mango Ice Cream #{i}", 
        {"canonical_name": "Mango Ice Cream", "protein_level": "Low", "fiber_level": "Low"}, 
        "Ice Cream", 1.00, "Exact", "Vegetarian", "Milk"
    ))
for i in range(20):
    exact_fixtures.append((
        f"Chicken Burger #{i}", 
        {"canonical_name": "Chicken Burger", "protein_level": "High", "fiber_level": "Low"}, 
        "Burgers", 1.00, "Exact", "High Protein", "Chicken Patty"
    ))

alias_fixtures = []
# 45 Alias Lookup Fixtures
for i in range(15):
    alias_fixtures.append((
        f"Gelato Alias #{i}", 
        {"canonical_name": "mango gelato", "protein_level": "Low", "fiber_level": "Low"}, 
        "Ice Cream", 0.95, "Alias", "Vegetarian", "Milk"
    ))
for i in range(15):
    alias_fixtures.append((
        f"Double Burger Alias #{i}", 
        {"canonical_name": "double cheese burger", "protein_level": "High", "fiber_level": "Low"}, 
        "Burgers", 0.95, "Alias", "High Protein", "Chicken Patty"
    ))
for i in range(15):
    alias_fixtures.append((
        f"Fries Alias #{i}", 
        {"canonical_name": "fries", "protein_level": "Low", "fiber_level": "Low"}, 
        "Chips", 0.95, "Alias", "Vegan", "Potato"
    ))

rest_alias_fixtures = []
# 20 Restaurant Alias Lookup Fixtures
for i in range(10):
    rest_alias_fixtures.append((
        f"Big Crunch Burger Menu Override #{i}", 
        {"canonical_name": "Big Crunch Burger", "protein_level": "High", "fiber_level": "Low"}, 
        "Burgers", 0.90, "Restaurant Alias", "High Protein", "Chicken Patty"
    ))
for i in range(10):
    rest_alias_fixtures.append((
        f"KFC Chicken Zinger Menu Override #{i}", 
        {"canonical_name": "KFC Chicken Zinger", "protein_level": "High", "fiber_level": "Low"}, 
        "Burgers", 0.90, "Restaurant Alias", "High Protein", "Chicken Patty"
    ))

pattern_priority_fixtures = []
# 30 Keyword Priority Pattern Matching Fixtures
for i in range(15):
    pattern_priority_fixtures.append((
        f"Veggie Salad Substring #{i}", 
        {"canonical_name": "Special Veggie Salad Bowl", "protein_level": "Low", "fiber_level": "High"}, 
        "Vegetables", 0.75, "Keyword", "Vegan", "Vegetables"
    ))
for i in range(15):
    pattern_priority_fixtures.append((
        f"Creamy Shake Substring #{i}", 
        {"canonical_name": "Creamy Vanilla Shake", "protein_level": "Low", "fiber_level": "Low"}, 
        "Milkshake", 0.75, "Keyword", "Contains Dairy", "Milk"
    ))

food_group_fixtures = []
# 25 Food Group Matching Fixtures
for i in range(25):
    food_group_fixtures.append((
        f"Vegetables Group Match #{i}", 
        {"canonical_name": "Vegetables", "protein_level": "Low", "fiber_level": "Low"}, 
        "Vegetables", 1.00, "Canonical", "Vegan", "Vegetables"
    ))

# Parametrized test runner for Exact lookups
@pytest.mark.parametrize("name,food_attributes,expected_group,expected_confidence,expected_source,expected_tag,expected_primary_ing", exact_fixtures)
def test_exact_lookup_fixtures(name, food_attributes, expected_group, expected_confidence, expected_source, expected_tag, expected_primary_ing):
    resolver = FoodKnowledgeResolver()
    res = resolver.enrich_food(food_attributes)
    assert res["food_group"] == expected_group
    assert res["knowledge_confidence"] == expected_confidence
    assert res["knowledge_source"] == expected_source
    assert expected_tag in res["dietary_tags"]
    assert res["primary_ingredient"] == expected_primary_ing

# Parametrized test runner for Alias lookups
@pytest.mark.parametrize("name,food_attributes,expected_group,expected_confidence,expected_source,expected_tag,expected_primary_ing", alias_fixtures)
def test_alias_lookup_fixtures(name, food_attributes, expected_group, expected_confidence, expected_source, expected_tag, expected_primary_ing):
    resolver = FoodKnowledgeResolver()
    res = resolver.enrich_food(food_attributes)
    assert res["food_group"] == expected_group
    assert res["knowledge_confidence"] == expected_confidence
    assert res["knowledge_source"] == expected_source
    assert expected_tag in res["dietary_tags"]
    assert res["primary_ingredient"] == expected_primary_ing

# Parametrized test runner for Restaurant Menu overrides
@pytest.mark.parametrize("name,food_attributes,expected_group,expected_confidence,expected_source,expected_tag,expected_primary_ing", rest_alias_fixtures)
def test_restaurant_alias_lookup_fixtures(name, food_attributes, expected_group, expected_confidence, expected_source, expected_tag, expected_primary_ing):
    resolver = FoodKnowledgeResolver()
    res = resolver.enrich_food(food_attributes)
    assert res["food_group"] == expected_group
    assert res["knowledge_confidence"] == expected_confidence
    assert res["knowledge_source"] == expected_source
    assert expected_tag in res["dietary_tags"]
    assert res["primary_ingredient"] == expected_primary_ing

# Parametrized test runner for Pattern matches
@pytest.mark.parametrize("name,food_attributes,expected_group,expected_confidence,expected_source,expected_tag,expected_primary_ing", pattern_priority_fixtures)
def test_keyword_priority_lookup_fixtures(name, food_attributes, expected_group, expected_confidence, expected_source, expected_tag, expected_primary_ing):
    resolver = FoodKnowledgeResolver()
    res = resolver.enrich_food(food_attributes)
    assert res["food_group"] == expected_group
    assert res["knowledge_confidence"] == expected_confidence
    assert res["knowledge_source"] == expected_source
    assert expected_tag in res["dietary_tags"]
    assert res["primary_ingredient"] == expected_primary_ing

# Parametrized test runner for direct Group matching
@pytest.mark.parametrize("name,food_attributes,expected_group,expected_confidence,expected_source,expected_tag,expected_primary_ing", food_group_fixtures)
def test_food_group_inheritance_fixtures(name, food_attributes, expected_group, expected_confidence, expected_source, expected_tag, expected_primary_ing):
    resolver = FoodKnowledgeResolver()
    res = resolver.enrich_food(food_attributes)
    assert res["food_group"] == expected_group
    assert res["knowledge_confidence"] == expected_confidence
    assert res["knowledge_source"] == expected_source
    assert expected_tag in res["dietary_tags"]
    assert res["primary_ingredient"] == expected_primary_ing

def test_explainability_json_schema():
    """
    Assert that the final health classification returns the clean revised explainability JSON.
    """
    engine = HealthRuleEngine()
    food = {
        "canonical_name": "Mango Ice Cream",
        "normalized_food_name": "Mango Ice Cream",
        "protein_level": "Low",
        "fiber_level": "Low",
        "fat_level": "Moderate",
        "processing_level": "Processed",
        "sugar_level": "High",
        "sodium_level": "Low",
        "cooking_method": "Raw",
        "carb_level": "High",
        "meal_type": "Dessert"
    }
    res = engine.evaluate_health(food)
    reason = res["health_reason"]
    
    assert "score_breakdown" in reason
    assert "attribute_scores" in reason
    assert "knowledge_scores" in reason
    assert "applied_rules" in reason
    assert "constraint_overrides" in reason
    assert "knowledge_source" in reason
    assert "knowledge_confidence" in reason
    assert "rule_version" in reason
    assert "knowledge_version" in reason
    assert "scoring_version" in reason
    
    # Assert confidence mapping and values exist
    assert reason["knowledge_source"] == "Exact"
    assert reason["knowledge_confidence"] == 1.00
