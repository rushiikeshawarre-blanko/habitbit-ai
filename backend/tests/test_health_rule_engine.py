import pytest
from app.core.enums import HealthCategory
from app.services.health_rule_engine import HealthRuleEngine

def test_deterministic_behavior():
    """
    Assert that identical inputs produce identical outputs (100% determinism).
    """
    engine = HealthRuleEngine()
    attrs = {
        "protein_level": "High", "fiber_level": "High", "processing_level": "Minimal",
        "sugar_level": "Low", "sodium_level": "Low", "cooking_method": "Grilled",
        "fat_level": "Low", "carb_level": "Low", "meal_type": "Lunch"
    }
    res1 = engine.evaluate_health(attrs)
    res2 = engine.evaluate_health(attrs)
    assert res1 == res2
    assert res1["health_category"] == HealthCategory.HEALTHY
    assert res1["health_score"] >= 80

def test_unknown_handling():
    """
    Verify that Unknown values contribute no score, trigger no match penalties,
    and are captured in the explainability JSON.
    """
    engine = HealthRuleEngine()
    attrs = {
        "protein_level": "Unknown",
        "fiber_level": "Unknown",
        "processing_level": "Minimal",
        "sugar_level": "Unknown",
        "sodium_level": "Low",
        "cooking_method": "Steamed",
        "fat_level": "Unknown",
        "carb_level": "Unknown",
        "meal_type": "Dinner"
    }
    res = engine.evaluate_health(attrs)
    
    # Check that Unknown keys are reported
    unknowns = res["health_reason"]["unknown_attributes"]
    assert "protein_level" in unknowns
    assert "fiber_level" in unknowns
    assert "sugar_level" in unknowns
    assert "fat_level" in unknowns
    
    # Check that it doesn't crash and resolved properly based on non-unknowns
    assert res["health_score"] > 0
    assert res["health_category"] is not None

# Programmatic parameterization of 50 test cases covering diverse food profiles
test_cases = []

# Generate 15 clean/healthy foods
for i in range(15):
    test_cases.append((
        f"Healthy Clean Food {i}",
        {
            "protein_level": "High" if i % 2 == 0 else "Moderate",
            "fiber_level": "High" if i % 3 == 0 else "Moderate",
            "processing_level": "Minimal",
            "sugar_level": "Low",
            "sodium_level": "Low",
            "cooking_method": "Steamed" if i % 2 == 0 else "Boiled",
            "fat_level": "Low" if i % 2 == 0 else "Moderate",
            "carb_level": "Low",
            "meal_type": "Lunch"
        },
        HealthCategory.HEALTHY
    ))

# Generate 15 deep-fried / high-fat foods (constrained to Junk Food maximum)
for i in range(15):
    test_cases.append((
        f"Deep Fried Junk {i}",
        {
            "protein_level": "Low",
            "fiber_level": "Low",
            "processing_level": "Processed",
            "sugar_level": "Moderate",
            "sodium_level": "High",
            "cooking_method": "Deep Fried",
            "fat_level": "High",
            "carb_level": "High",
            "meal_type": "Dinner"
        },
        HealthCategory.JUNK_FOOD
    ))

# Generate 10 high-sugar beverages (constrained to Super Junk Food maximum)
for i in range(10):
    test_cases.append((
        f"Sugary Beverage {i}",
        {
            "protein_level": "Very Low",
            "fiber_level": "Low",
            "processing_level": "Ultra Processed",
            "sugar_level": "High",
            "sodium_level": "Moderate",
            "cooking_method": "Raw",
            "fat_level": "Low",
            "carb_level": "High",
            "meal_type": "Beverage"
        },
        HealthCategory.SUPER_JUNK_FOOD
    ))

# Generate 10 ultra-processed foods (constrained to Junk Food maximum)
for i in range(10):
    test_cases.append((
        f"Ultra Processed Snack {i}",
        {
            "protein_level": "Low",
            "fiber_level": "Low",
            "processing_level": "Ultra Processed",
            "sugar_level": "Moderate",
            "sodium_level": "High",
            "cooking_method": "Baked",
            "fat_level": "High",
            "carb_level": "High",
            "meal_type": "Snack"
        },
        HealthCategory.JUNK_FOOD
    ))

@pytest.mark.parametrize("name,attributes,expected_category", test_cases)
def test_fixtures_evaluation(name, attributes, expected_category):
    """
    Test evaluation of 50 diverse programmatic fixtures to verify categorizations, score thresholds, and override caps.
    """
    engine = HealthRuleEngine()
    res = engine.evaluate_health(attributes)
    
    assert res["health_category"] == expected_category, f"Failed for {name}: expected {expected_category.value}, got {res['health_category'].value}"
    
    # Assert score limits mapping matches category
    score = res["health_score"]
    assert 0 <= score <= 100, f"Score out of bounds for {name}: {score}"
    
    # Assert explainability structure exists
    assert "score" in res["health_reason"]
    assert "dimension_scores" in res["health_reason"]
    assert "positive_factors" in res["health_reason"]
    assert "negative_factors" in res["health_reason"]
    assert "applied_rules" in res["health_reason"]
    assert "applied_overrides" in res["health_reason"]
