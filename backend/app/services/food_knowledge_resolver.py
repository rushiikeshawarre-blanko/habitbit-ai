import logging
from typing import Dict, Any, List

from app.services.knowledge_provider import KnowledgeProvider
from app.services.json_knowledge_provider import JsonKnowledgeProvider

logger = logging.getLogger(__name__)

class FoodKnowledgeResolver:
    _provider: KnowledgeProvider = None
    
    # Observability metrics
    cache_hits = 0
    cache_misses = 0

    def __init__(self, provider: KnowledgeProvider = None):
        if provider is None:
            if FoodKnowledgeResolver._provider is None:
                FoodKnowledgeResolver._provider = JsonKnowledgeProvider()
            self.provider = FoodKnowledgeResolver._provider
        else:
            self.provider = provider

    @property
    def enrichment_version(self) -> str:
        return self.provider.get_version()

    def enrich_food(self, food_record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enriches a single food classification record with nutritional knowledge metadata.
        Uses a deterministic matching hierarchy with inheritance.
        """
        defaults = self.provider.get_defaults()
        food_groups = self.provider.get_food_groups()
        exact_foods = self.provider.get_exact_foods()
        aliases = self.provider.get_aliases()
        restaurant_aliases = self.provider.get_restaurant_aliases()
        patterns = self.provider.get_patterns()

        canonical_name = food_record.get("canonical_name") or ""
        normalized_name = food_record.get("normalized_food_name") or ""
        cuisine = food_record.get("cuisine") or ""

        canonical_lower = canonical_name.strip().lower()
        normalized_lower = normalized_name.strip().lower()

        resolved_source = "Fallback"
        resolved_confidence = 0.30
        trace = ""
        matched_data = {}
        matched_group_name = None

        # Precedence 1: Exact Match in exact_foods.json
        for exact_name, data in exact_foods.items():
            if exact_name.lower() == canonical_lower or exact_name.lower() == normalized_lower:
                matched_data = data
                matched_group_name = data.get("food_group")
                resolved_source = "Exact"
                resolved_confidence = 1.00
                trace = f"Exact Match: '{exact_name}' found in exact_foods.json"
                break

        # Precedence 2: Canonical Group match (e.g. food name matches a food group directly)
        if not matched_data:
            for group_name, group_data in food_groups.items():
                if group_name.lower() == canonical_lower or group_name.lower() == normalized_lower:
                    matched_group_name = group_name
                    resolved_source = "Canonical"
                    resolved_confidence = 1.00
                    trace = f"Canonical Match: Name matches food group '{group_name}' directly"
                    break

        # Precedence 3: Global Alias match in aliases.json
        if not matched_data and not matched_group_name:
            target_name = aliases.get(canonical_lower) or aliases.get(normalized_lower)
            if target_name:
                resolved_source = "Alias"
                resolved_confidence = 0.95
                trace = f"Alias Match: alias maps to canonical '{target_name}'"
                # Look up target in exact_foods
                for exact_name, data in exact_foods.items():
                    if exact_name.lower() == target_name.lower():
                        matched_data = data
                        matched_group_name = data.get("food_group")
                        trace += f" -> exact_foods.json: '{exact_name}'"
                        break
                if not matched_group_name:
                    # Target might be a group name
                    for group_name, group_data in food_groups.items():
                        if group_name.lower() == target_name.lower():
                            matched_group_name = group_name
                            trace += f" -> food_groups.json: '{group_name}'"
                            break

        # Precedence 4: Restaurant Alias match in restaurant_aliases.json
        if not matched_data and not matched_group_name:
            target_name = restaurant_aliases.get(canonical_lower) or restaurant_aliases.get(normalized_lower)
            if target_name:
                resolved_source = "Restaurant Alias"
                resolved_confidence = 0.90
                trace = f"Restaurant Alias Match: maps to canonical '{target_name}'"
                for exact_name, data in exact_foods.items():
                    if exact_name.lower() == target_name.lower():
                        matched_data = data
                        matched_group_name = data.get("food_group")
                        trace += f" -> exact_foods.json: '{exact_name}'"
                        break
                if not matched_group_name:
                    for group_name, group_data in food_groups.items():
                        if group_name.lower() == target_name.lower():
                            matched_group_name = group_name
                            trace += f" -> food_groups.json: '{group_name}'"
                            break

        # Precedence 5: Keyword pattern match in patterns.json (using word boundary check)
        if not matched_data and not matched_group_name:
            import re
            words_canonical = re.findall(r'\b\w+\b', canonical_lower)
            words_normalized = re.findall(r'\b\w+\b', normalized_lower)
            all_words = set(words_canonical + words_normalized)

            for pattern in patterns:
                keyword = pattern.get("keyword", "").lower()
                if not keyword:
                    continue
                
                is_match = False
                if " " in keyword:
                    if keyword in canonical_lower or keyword in normalized_lower:
                        is_match = True
                else:
                    if keyword in all_words:
                        is_match = True
                        
                if is_match:
                    matched_group_name = pattern.get("food_group")
                    resolved_source = "Keyword"
                    resolved_confidence = 0.75
                    trace = f"Keyword Match: matched keyword pattern '{keyword}' with priority {pattern.get('priority', 0)}"
                    break

        # Precedence 6: Food group matching (look if group name exists as a whole word in the food name)
        if not matched_data and not matched_group_name:
            import re
            words_canonical = re.findall(r'\b\w+\b', canonical_lower)
            words_normalized = re.findall(r'\b\w+\b', normalized_lower)
            all_words = set(words_canonical + words_normalized)
            
            for group_name in food_groups.keys():
                if group_name.lower() in all_words:
                    matched_group_name = group_name
                    resolved_source = "Food Group"
                    resolved_confidence = 0.60
                    trace = f"Food Group Match: name contains group '{group_name}'"
                    break

        # Precedence 7: Fallback defaults
        if not matched_data and not matched_group_name:
            matched_data = defaults
            matched_group_name = defaults.get("food_group", "Snacks")
            resolved_source = "Fallback"
            resolved_confidence = 0.30
            trace = "Fallback: No match found, resolved using global defaults"

        # Apply Inheritance Layer:
        # Load defaults from the matched food group
        group_defaults = food_groups.get(matched_group_name) or {}
        
        # Only treat matched_data as exact food specifications if it came from exact_foods, aliases, or restaurant overrides
        exact_specs = matched_data if resolved_source in ["Exact", "Alias", "Restaurant Alias"] else {}
        
        # Merge properties: exact_specs -> food_record -> group_defaults -> global_defaults
        food_group = exact_specs.get("food_group") or matched_group_name or group_defaults.get("food_group") or defaults.get("food_group")
        glycemic_load = exact_specs.get("glycemic_load") or group_defaults.get("glycemic_load") or defaults.get("glycemic_load")
        fat_quality = exact_specs.get("fat_quality") or group_defaults.get("fat_quality") or defaults.get("fat_quality")
        
        # Fruit/Vegetable percentage defaults to 0 if not specified
        fruit_veg_pct = exact_specs.get("fruit_vegetable_percentage")
        if fruit_veg_pct is None:
            fruit_veg_pct = group_defaults.get("fruit_vegetable_percentage")
        if fruit_veg_pct is None:
            fruit_veg_pct = defaults.get("fruit_vegetable_percentage", 0)
        fruit_veg_pct = int(fruit_veg_pct)
        
        beverage_type = exact_specs.get("beverage_type") or group_defaults.get("beverage_type") or defaults.get("beverage_type")
        
        nova_group = exact_specs.get("nova_group")
        if nova_group is None:
            nova_group = group_defaults.get("nova_group")
        if nova_group is None:
            nova_group = defaults.get("nova_group", 1)
        nova_group = int(nova_group)

        primary_ing = exact_specs.get("primary_ingredient") or group_defaults.get("primary_ingredient") or defaults.get("primary_ingredient")
        secondary_ings = exact_specs.get("secondary_ingredients") or group_defaults.get("secondary_ingredients") or defaults.get("secondary_ingredients") or []
        resolved_cuisine = exact_specs.get("cuisine") or group_defaults.get("cuisine") or defaults.get("cuisine") or cuisine or "Global"
        meal_type = exact_specs.get("meal_type") or food_record.get("meal_type") or group_defaults.get("meal_type") or defaults.get("meal_type") or "Snack"

        # dietary_tags collection
        dietary_tags_set = set()
        
        # Predefined tags
        config_tags = exact_specs.get("dietary_tags") or group_defaults.get("dietary_tags") or defaults.get("dietary_tags") or []
        for tag in config_tags:
            dietary_tags_set.add(tag)
            
        # Dynamic rules based on food group and attributes
        if food_group in ["Vegetables", "Fruits"]:
            dietary_tags_set.add("Vegetarian")
            dietary_tags_set.add("Vegan")
        elif food_group in ["Dairy", "Ice Cream", "Milkshake"]:
            dietary_tags_set.add("Vegetarian")
            dietary_tags_set.add("Contains Dairy")
        elif food_group == "Nuts":
            dietary_tags_set.add("Contains Nuts")
            dietary_tags_set.add("Vegetarian")
            dietary_tags_set.add("Vegan")
        elif food_group == "Seafood":
            dietary_tags_set.add("Contains Seafood")
            
        if food_record.get("protein_level") == "High":
            dietary_tags_set.add("High Protein")
        if food_record.get("fiber_level") == "High":
            dietary_tags_set.add("High Fiber")
        if food_record.get("carb_level") in ["Low", "Very Low"]:
            dietary_tags_set.add("Low Carb")

        # Dynamic cleanup of Vegetarian/Vegan tags if it's non-vegetarian
        import re
        words_canonical = re.findall(r'\b\w+\b', canonical_lower)
        words_normalized = re.findall(r'\b\w+\b', normalized_lower)
        all_words = set(words_canonical + words_normalized)

        is_non_veg = False
        non_veg_keywords = ["chicken", "mutton", "egg", "eggs", "fish", "meat", "pork", "beef", "shrimp", "prawn", "crab", "lobster", "bacon", "turkey", "salami", "pepperoni", "ham"]
        
        # Check if any non-veg keyword is a whole word
        for keyword in non_veg_keywords:
            if keyword in all_words:
                is_non_veg = True
                break
                
        # Check protein_source
        protein_source_val = (food_record.get("protein_source") or "").strip().lower()
        if protein_source_val in ["chicken", "mutton", "egg", "eggs", "fish", "seafood", "beef", "pork", "animal", "turkey"]:
            is_non_veg = True
            
        # Check food_group
        if food_group in ["Poultry", "Red Meat", "Seafood"]:
            is_non_veg = True
            
        if is_non_veg:
            dietary_tags_set.discard("Vegetarian")
            dietary_tags_set.discard("Vegan")

        dietary_tags_list = sorted(list(dietary_tags_set))

        # Observability tracking
        if resolved_source == "Fallback":
            FoodKnowledgeResolver.cache_misses += 1
        else:
            FoodKnowledgeResolver.cache_hits += 1

        return {
            "food_group": food_group,
            "glycemic_load": glycemic_load,
            "fat_quality": fat_quality,
            "fruit_vegetable_percentage": fruit_veg_pct,
            "beverage_type": beverage_type,
            "nova_group": nova_group,
            "enrichment_version": self.enrichment_version,
            
            # Principled resolver fields
            "knowledge_source": resolved_source,
            "knowledge_confidence": float(resolved_confidence),
            "knowledge_trace": trace,
            "dietary_tags": dietary_tags_list,
            "primary_ingredient": primary_ing,
            "secondary_ingredients": list(secondary_ings),
            "cuisine": resolved_cuisine,
            "meal_type": meal_type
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
