import os
import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

# File paths
CORE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOD_KNOWLEDGE_PATH = os.path.join(CORE_DIR, "core", "food_knowledge.json")

class FoodKnowledgeEngine:
    _cached_config = None

    def __init__(self):
        self.load_config()

    @classmethod
    def load_config(cls) -> dict:
        if cls._cached_config is None:
            if os.path.exists(FOOD_KNOWLEDGE_PATH):
                try:
                    with open(FOOD_KNOWLEDGE_PATH, "r") as f:
                        cls._cached_config = json.load(f)
                except Exception as e:
                    logger.error(f"Failed to read food_knowledge.json: {e}")
            
            if cls._cached_config is None:
                # Basic fallback config
                cls._cached_config = {
                    "enrichment_version": "v1.0-fallback",
                    "exact_mappings": {},
                    "aliases": {},
                    "patterns": [],
                    "food_groups": {},
                    "fallbacks": {
                        "food_group": "Snacks",
                        "glycemic_load": "Medium",
                        "fat_quality": "Mixed",
                        "fruit_vegetable_percentage": 0,
                        "portion_category": "Meal",
                        "beverage_type": "None",
                        "nova_group": 3
                    }
                }
        return cls._cached_config

    @property
    def enrichment_version(self) -> str:
        return self.load_config().get("enrichment_version", "v1.0")

    def enrich_food(self, food_record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enriches a single food classification record with nutritional knowledge metadata.
        Uses a deterministic lookup strategy.
        """
        config = self.load_config()
        exact_mappings = config.get("exact_mappings", {})
        aliases = config.get("aliases", {})
        patterns = config.get("patterns", [])
        food_groups = config.get("food_groups", {})
        fallbacks = config.get("fallbacks", {})

        canonical_name = food_record.get("canonical_name") or ""
        normalized_name = food_record.get("normalized_food_name") or ""
        cuisine = food_record.get("cuisine") or ""

        # Normalize lookups to case-insensitive matching
        canonical_lower = canonical_name.strip().lower()
        normalized_lower = normalized_name.strip().lower()

        # Step 1: Exact canonical match
        # Try exact lookup for canonical name
        for exact_name, data in exact_mappings.items():
            if exact_name.lower() == canonical_lower:
                return self._finalize_enrichment(data)
                
        # Try exact lookup for normalized name
        for exact_name, data in exact_mappings.items():
            if exact_name.lower() == normalized_lower:
                return self._finalize_enrichment(data)

        # Step 2: Alias lookup
        mapped_target = None
        for alias_key, target_name in aliases.items():
            if alias_key.lower() == canonical_lower or alias_key.lower() == normalized_lower:
                mapped_target = target_name
                break
                
        if mapped_target:
            for exact_name, data in exact_mappings.items():
                if exact_name.lower() == mapped_target.lower():
                    return self._finalize_enrichment(data)

        # Step 3: Cuisine lookup
        if cuisine:
            cuisine_lower = cuisine.strip().lower()
            for group_name, group_data in food_groups.items():
                if group_name.lower() in cuisine_lower:
                    return self._finalize_enrichment(group_data, group_name)

        # Step 4 & 5: Food group keyword lookup / pattern matching
        import re
        words_canonical = re.findall(r'\b\w+\b', canonical_lower)
        words_normalized = re.findall(r'\b\w+\b', normalized_lower)
        all_words = set(words_canonical + words_normalized)

        matched_group = None
        for pattern in patterns:
            keyword = pattern.get("keyword", "").lower()
            if not keyword:
                continue
                
            if " " in keyword:
                # Multi-word match
                if keyword in canonical_lower or keyword in normalized_lower:
                    matched_group = pattern.get("food_group")
                    break
            else:
                # Single-word boundary match
                if keyword in all_words:
                    matched_group = pattern.get("food_group")
                    break

        # If a food group was resolved via keyword/pattern, load its group defaults
        if matched_group:
            for group_name, group_data in food_groups.items():
                if group_name.lower() == matched_group.lower():
                    return self._finalize_enrichment(group_data, group_name)

        # Step 6: Fallback defaults
        return self._finalize_enrichment(fallbacks)

    def _finalize_enrichment(self, data: Dict[str, Any], resolved_group: str = None) -> Dict[str, Any]:
        """
        Populates resolved knowledge dictionary, mapping enums and versioning info.
        """
        config = self.load_config()
        fallbacks = config.get("fallbacks", {})
        
        food_group = data.get("food_group") or resolved_group or fallbacks.get("food_group")
        
        return {
            "food_group": food_group,
            "glycemic_load": data.get("glycemic_load") or fallbacks.get("glycemic_load"),
            "fat_quality": data.get("fat_quality") or fallbacks.get("fat_quality"),
            "fruit_vegetable_percentage": int(data.get("fruit_vegetable_percentage", fallbacks.get("fruit_vegetable_percentage", 0))),
            "portion_category": data.get("portion_category") or fallbacks.get("portion_category"),
            "beverage_type": data.get("beverage_type") or fallbacks.get("beverage_type"),
            "nova_group": int(data.get("nova_group", fallbacks.get("nova_group", 1))),
            "enrichment_version": self.enrichment_version
        }

    def enrich_foods_batch(self, foods_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Enriches a batch of food records in-memory.
        """
        enriched_list = []
        for food in foods_list:
            enriched_data = self.enrich_food(food)
            enriched_record = food.copy()
            enriched_record.update(enriched_data)
            enriched_list.append(enriched_record)
        return enriched_list
