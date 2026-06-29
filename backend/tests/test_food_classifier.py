import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.food_normalizer import normalize_food_name
from app.services.food_classifier_service import FoodClassifierService
from app.services.openai_provider import OpenAIProvider
from app.core.enums import (
    ProteinLevel, CarbLevel, FatLevel, FiberLevel, SugarLevel, SodiumLevel,
    ProcessingLevel, CookingMethod, MealType, ConfidenceLevel, ClassificationStatus
)

def test_food_normalization():
    """
    Verify deterministic food normalization rules.
    """
    assert normalize_food_name("Chicken Shawarma Plate") == "Chicken Shawarma"
    assert normalize_food_name("Chicken Shawarma Platter") == "Chicken Shawarma"
    assert normalize_food_name("Paneer Butter Masala (Full)") == "Paneer Butter Masala"
    assert normalize_food_name("Large Coke") == "Coca-Cola"
    assert normalize_food_name("Veg Burger Meal") == "Veg Burger"
    assert normalize_food_name("Large French Fries") == "French Fries"
    assert normalize_food_name("500ml Diet Coke") == "Diet Coca-Cola"
    assert normalize_food_name("  Paneer Tikka Double Qty  ") == "Paneer Tikka"

@pytest.mark.anyio
@patch("app.services.supabase_client.SupabaseClient.get_food_classifications_batch")
@patch("app.services.supabase_client.SupabaseClient.save_food_classifications_bulk")
async def test_classifier_cache_hit(mock_save, mock_get_batch):
    """
    Verify that cache hits skip the AI provider and return cached DB data.
    """
    mock_get_batch.return_value = {
        "Chicken Burger": {
            "id": "cached-uuid-1",
            "raw_food_name": "Chicken Burger",
            "normalized_food_name": "Chicken Burger",
            "status": ClassificationStatus.COMPLETED.value,
            "protein_level": ProteinLevel.HIGH.value
        }
    }
    
    mock_provider = MagicMock(spec=OpenAIProvider)
    mock_provider.provider_version = "openai-v1"
    mock_provider.prompt_version = "food-prompt-v1"
    
    service = FoodClassifierService(provider=mock_provider)
    result = await service.classify_foods(["Chicken Burger"])
    
    assert result["metrics"]["total_items"] == 1
    assert result["metrics"]["unique_items"] == 1
    assert result["metrics"]["cache_hits"] == 1
    assert result["metrics"]["cache_misses"] == 0
    assert result["metrics"]["api_calls"] == 0
    
    mock_get_batch.assert_called_once_with(["Chicken Burger"])
    mock_provider.classify_foods_batch.assert_not_called()
    mock_save.assert_not_called()

@pytest.mark.anyio
@patch("app.services.supabase_client.SupabaseClient.get_food_classifications_batch")
@patch("app.services.supabase_client.SupabaseClient.save_food_classifications_bulk")
async def test_classifier_cache_miss(mock_save_bulk, mock_get_batch):
    """
    Verify cache misses invoke the batch provider and persist results.
    """
    mock_get_batch.return_value = {}
    mock_save_bulk.return_value = [{
        "status": ClassificationStatus.COMPLETED.value,
        "normalized_food_name": "Chicken Shawarma",
        "raw_food_name": "Chicken Shawarma Platter"
    }]
    
    mock_provider = MagicMock(spec=OpenAIProvider)
    mock_provider.provider_version = "openai-v1"
    mock_provider.prompt_version = "food-prompt-v1"
    mock_provider.classify_foods_batch.return_value = [
        {
            "normalized_food_name": "Chicken Shawarma",
            "canonical_name": "Chicken Shawarma Wrap",
            "protein_level": ProteinLevel.HIGH.value,
            "carb_level": CarbLevel.MODERATE.value,
            "fat_level": FatLevel.MODERATE.value,
            "fiber_level": FiberLevel.LOW.value,
            "sugar_level": SugarLevel.LOW.value,
            "sodium_level": SodiumLevel.HIGH.value,
            "cooking_method": CookingMethod.GRILLED.value,
            "processing_level": ProcessingLevel.MINIMAL.value,
            "protein_source": "Chicken",
            "meal_type": MealType.LUNCH.value,
            "cuisine": "Middle Eastern",
            "confidence_level": ConfidenceLevel.HIGH.value,
            "confidence_score": 0.95,
            "classification_reason": "High protein grilled wrap"
        }
    ]
    
    service = FoodClassifierService(provider=mock_provider)
    result = await service.classify_foods(["Chicken Shawarma Platter"])
    
    assert result["metrics"]["total_items"] == 1
    assert result["metrics"]["unique_items"] == 1
    assert result["metrics"]["cache_hits"] == 0
    assert result["metrics"]["cache_misses"] == 1
    assert result["metrics"]["api_calls"] == 1
    assert result["metrics"]["newly_classified"] == 1
    
    mock_get_batch.assert_called_once_with(["Chicken Shawarma"])
    mock_provider.classify_foods_batch.assert_called_once_with(["Chicken Shawarma"])
    assert mock_save_bulk.call_count == 2
    
    saved_payload = mock_save_bulk.call_args_list[1][0][0][0]
    assert saved_payload["normalized_food_name"] == "Chicken Shawarma"
    assert saved_payload["canonical_name"] == "Chicken Shawarma Wrap"
    assert saved_payload["status"] == ClassificationStatus.COMPLETED.value
    assert saved_payload["classified_at"] is not None

@pytest.mark.anyio
@patch("app.services.supabase_client.SupabaseClient.get_food_classifications_batch")
@patch("app.services.supabase_client.SupabaseClient.save_food_classifications_bulk")
async def test_dry_run_mode(mock_save_bulk, mock_get_batch):
    """
    Verify dry_run mode executes classification steps but skips DB save.
    """
    mock_get_batch.return_value = {}
    
    mock_provider = MagicMock(spec=OpenAIProvider)
    mock_provider.provider_version = "openai-v1"
    mock_provider.prompt_version = "food-prompt-v1"
    mock_provider.classify_foods_batch.return_value = [
        {
            "normalized_food_name": "Brownie",
            "canonical_name": "Chocolate Brownie",
            "protein_level": ProteinLevel.LOW.value,
            "carb_level": CarbLevel.HIGH.value,
            "fat_level": FatLevel.HIGH.value,
            "fiber_level": FiberLevel.LOW.value,
            "sugar_level": SugarLevel.HIGH.value,
            "sodium_level": SodiumLevel.LOW.value,
            "cooking_method": CookingMethod.BAKED.value,
            "processing_level": ProcessingLevel.ULTRA_PROCESSED.value,
            "protein_source": "Dairy",
            "meal_type": MealType.DESSERT.value,
            "cuisine": "Western",
            "confidence_level": ConfidenceLevel.HIGH.value,
            "confidence_score": 0.98,
            "classification_reason": "Sugary baked dessert"
        }
    ]
    
    service = FoodClassifierService(provider=mock_provider)
    result = await service.classify_foods(["Brownie"], dry_run=True)
    
    assert result["metrics"]["api_calls"] == 1
    assert result["metrics"]["newly_classified"] == 1
    
    mock_get_batch.assert_called_once_with(["Brownie"])
    mock_provider.classify_foods_batch.assert_called_once_with(["Brownie"])
    mock_save_bulk.assert_not_called()

@pytest.mark.anyio
@patch("app.services.supabase_client.SupabaseClient.get_food_classifications_batch")
@patch("app.services.supabase_client.SupabaseClient.save_food_classifications_bulk")
async def test_duplicate_protection_and_batching(mock_save_bulk, mock_get_batch):
    """
    Verify that duplicate food items are batched, looked up once, and metrics count uniquely.
    """
    mock_get_batch.return_value = {}
    mock_save_bulk.return_value = [{
        "status": ClassificationStatus.COMPLETED.value,
        "normalized_food_name": "Paneer Tikka"
    }]
    
    mock_provider = MagicMock(spec=OpenAIProvider)
    mock_provider.provider_version = "openai-v1"
    mock_provider.prompt_version = "food-prompt-v1"
    mock_provider.classify_foods_batch.return_value = [
        {
            "normalized_food_name": "Paneer Tikka",
            "canonical_name": "Paneer Tikka",
            "protein_level": ProteinLevel.HIGH.value,
            "carb_level": CarbLevel.LOW.value,
            "fat_level": FatLevel.HIGH.value,
            "fiber_level": FiberLevel.LOW.value,
            "sugar_level": SugarLevel.LOW.value,
            "sodium_level": SodiumLevel.MODERATE.value,
            "cooking_method": CookingMethod.GRILLED.value,
            "processing_level": ProcessingLevel.MINIMAL.value,
            "protein_source": "Paneer",
            "meal_type": MealType.DINNER.value,
            "cuisine": "Indian",
            "confidence_level": ConfidenceLevel.HIGH.value,
            "confidence_score": 0.99,
            "classification_reason": "Grilled cheese dish"
        }
    ]
    
    service = FoodClassifierService(provider=mock_provider)
    result = await service.classify_foods(["Paneer Tikka Platter", "Paneer Tikka Meal"])
    
    # Assert metrics operate on unique normalized names
    assert result["metrics"]["total_items"] == 2
    assert result["metrics"]["unique_items"] == 1
    assert result["metrics"]["cache_hits"] == 0
    assert result["metrics"]["cache_misses"] == 1  # 1 unique miss
    assert result["metrics"]["newly_classified"] == 1  # 1 unique classification
    
    mock_get_batch.assert_called_once_with(["Paneer Tikka"])
    mock_provider.classify_foods_batch.assert_called_once_with(["Paneer Tikka"])
    assert mock_save_bulk.call_count == 2

@pytest.mark.anyio
@patch("app.services.supabase_client.SupabaseClient.get_food_classifications_batch")
@patch("app.services.supabase_client.SupabaseClient.save_food_classifications_bulk")
async def test_mismatch_logging(mock_save_bulk, mock_get_batch):
    """
    Verify mismatches between normalizer and provider names are logged, falling back to normalizer keys.
    """
    mock_get_batch.return_value = {}
    mock_save_bulk.return_value = [{
        "status": ClassificationStatus.COMPLETED.value,
        "normalized_food_name": "Veg Burger"
    }]
    
    mock_provider = MagicMock(spec=OpenAIProvider)
    mock_provider.provider_version = "openai-v1"
    mock_provider.prompt_version = "food-prompt-v1"
    mock_provider.classify_foods_batch.return_value = [
        {
            "normalized_food_name": "Vegetable Burger",  # mismatch with "Veg Burger"
            "canonical_name": "Veggie Patty Burger",
            "protein_level": ProteinLevel.MODERATE.value,
            "carb_level": CarbLevel.HIGH.value,
            "fat_level": FatLevel.MODERATE.value,
            "fiber_level": FiberLevel.MODERATE.value,
            "sugar_level": SugarLevel.LOW.value,
            "sodium_level": SodiumLevel.HIGH.value,
            "cooking_method": CookingMethod.GRILLED.value,
            "processing_level": ProcessingLevel.PROCESSED.value,
            "protein_source": "Veggie Patty",
            "meal_type": MealType.LUNCH.value,
            "cuisine": "American",
            "confidence_level": ConfidenceLevel.MEDIUM.value,
            "confidence_score": 0.85,
            "classification_reason": "Processed burger"
        }
    ]
    
    service = FoodClassifierService(provider=mock_provider)
    
    with patch("app.services.food_classifier_service.logger.warning") as mock_warning:
        await service.classify_foods(["Veg Burger Meal"])
        
        assert mock_warning.call_count == 1
        assert "Name mismatch detected" in mock_warning.call_args[0][0]
        
    saved_payload = mock_save_bulk.call_args[0][0][0]
    assert saved_payload["normalized_food_name"] == "Veg Burger"

@pytest.mark.anyio
@patch("app.services.supabase_client.SupabaseClient.get_food_classifications_batch")
@patch("app.services.supabase_client.SupabaseClient.save_food_classifications_bulk")
async def test_failed_classification_persistence(mock_save_bulk, mock_get_batch):
    """
    Verify that when OpenAI classification fails, the failed status is persisted in the database.
    """
    mock_get_batch.return_value = {}
    
    mock_provider = MagicMock(spec=OpenAIProvider)
    mock_provider.provider_version = "openai-v1"
    mock_provider.prompt_version = "food-prompt-v1"
    # Simulate API failure / exception
    mock_provider.classify_foods_batch.side_effect = Exception("OpenAI API rate limit exceeded")
    
    service = FoodClassifierService(provider=mock_provider)
    result = await service.classify_foods(["Failed Food Dish"])
    
    # Verify metrics reflect the failure
    assert result["metrics"]["total_items"] == 1
    assert result["metrics"]["unique_items"] == 1
    assert result["metrics"]["cache_hits"] == 0
    assert result["metrics"]["cache_misses"] == 1
    assert result["metrics"]["failed"] == 1
    
    # save_food_classifications_bulk must be called twice:
    # 1. With Pending placeholder
    # 2. With Failed status record after exception
    assert mock_save_bulk.call_count == 2
    
    # Check the Pending save
    pending_payload = mock_save_bulk.call_args_list[0][0][0][0]
    assert pending_payload["normalized_food_name"] == "Failed Food Dish"
    assert pending_payload["status"] == "Pending"
    
    # Check the Failed save
    failed_payload = mock_save_bulk.call_args_list[1][0][0][0]
    assert failed_payload["normalized_food_name"] == "Failed Food Dish"
    assert failed_payload["status"] == "Failed"
