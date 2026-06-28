import os
import json
import logging
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field, ValidationError

from app.services.knowledge_provider import KnowledgeProvider

logger = logging.getLogger(__name__)

# Pydantic validation schemas
class DefaultModel(BaseModel):
    food_group: str
    glycemic_load: str
    fat_quality: str
    fruit_vegetable_percentage: int
    beverage_type: str
    nova_group: int
    dietary_tags: List[str]
    primary_ingredient: str
    secondary_ingredients: List[str]
    cuisine: str
    meal_type: str

class FoodGroupModel(BaseModel):
    glycemic_load: str
    fat_quality: str
    fruit_vegetable_percentage: int
    beverage_type: str
    nova_group: int
    dietary_tags: List[str]
    primary_ingredient: str
    secondary_ingredients: List[str]
    cuisine: str
    meal_type: str

class ExactFoodModel(BaseModel):
    food_group: str
    glycemic_load: Optional[str] = None
    fat_quality: Optional[str] = None
    fruit_vegetable_percentage: Optional[int] = None
    beverage_type: Optional[str] = None
    nova_group: Optional[int] = None
    dietary_tags: Optional[List[str]] = None
    primary_ingredient: Optional[str] = None
    secondary_ingredients: Optional[List[str]] = None
    cuisine: Optional[str] = None
    meal_type: Optional[str] = None

class PatternModel(BaseModel):
    keyword: str
    food_group: str
    priority: int = 0

class JsonKnowledgeProvider(KnowledgeProvider):
    def __init__(self, config_dir: str = None):
        if config_dir is None:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_dir = os.path.join(os.path.dirname(current_dir), "core", "knowledge")
            
        self.config_dir = config_dir
        self.defaults: Dict[str, Any] = {}
        self.food_groups: Dict[str, Any] = {}
        self.exact_foods: Dict[str, Any] = {}
        self.aliases: Dict[str, str] = {}
        self.restaurant_aliases: Dict[str, str] = {}
        self.patterns: List[Dict[str, Any]] = []
        self.version = "v2.0"
        
        self.load_and_validate_configs()

    def load_and_validate_configs(self):
        # Load and validate defaults.json
        defaults_path = os.path.join(self.config_dir, "defaults.json")
        defaults_data = self._read_json_file(defaults_path)
        try:
            DefaultModel(**defaults_data)
            self.defaults = defaults_data
        except ValidationError as e:
            logger.error(f"Validation failed for defaults.json: {e}")
            raise ValueError(f"Invalid defaults config layout: {e}")

        # Load and validate food_groups.json
        groups_path = os.path.join(self.config_dir, "food_groups.json")
        groups_data = self._read_json_file(groups_path)
        validated_groups = {}
        for group_name, group_val in groups_data.items():
            try:
                FoodGroupModel(**group_val)
                validated_groups[group_name] = group_val
            except ValidationError as e:
                logger.error(f"Validation failed for food group '{group_name}': {e}")
                raise ValueError(f"Invalid food group configuration for {group_name}: {e}")
        self.food_groups = validated_groups

        # Load and validate exact_foods.json
        exact_path = os.path.join(self.config_dir, "exact_foods.json")
        exact_data = self._read_json_file(exact_path)
        validated_exact = {}
        for food_name, food_val in exact_data.items():
            try:
                ExactFoodModel(**food_val)
                validated_exact[food_name] = food_val
            except ValidationError as e:
                logger.error(f"Validation failed for exact food '{food_name}': {e}")
                raise ValueError(f"Invalid exact food configuration for {food_name}: {e}")
        self.exact_foods = validated_exact

        # Load and validate aliases.json
        aliases_path = os.path.join(self.config_dir, "aliases.json")
        aliases_data = self._read_json_file(aliases_path)
        if not isinstance(aliases_data, dict):
            raise ValueError("aliases.json must be a flat dictionary")
        self.aliases = {str(k).lower(): str(v) for k, v in aliases_data.items()}

        # Load and validate restaurant_aliases.json
        rest_path = os.path.join(self.config_dir, "restaurant_aliases.json")
        rest_data = self._read_json_file(rest_path)
        if not isinstance(rest_data, dict):
            raise ValueError("restaurant_aliases.json must be a flat dictionary")
        self.restaurant_aliases = {str(k).lower(): str(v) for k, v in rest_data.items()}

        # Load and validate patterns.json
        patterns_path = os.path.join(self.config_dir, "patterns.json")
        patterns_data = self._read_json_file(patterns_path)
        if not isinstance(patterns_data, list):
            raise ValueError("patterns.json must be a list of pattern objects")
        validated_patterns = []
        for index, pat in enumerate(patterns_data):
            try:
                PatternModel(**pat)
                validated_patterns.append(pat)
            except ValidationError as e:
                logger.error(f"Validation failed for pattern index {index}: {e}")
                raise ValueError(f"Invalid pattern definition at index {index}: {e}")
        
        # Sort patterns by priority descending to make matching deterministic
        self.patterns = sorted(validated_patterns, key=lambda x: x.get("priority", 0), reverse=True)

    def _read_json_file(self, file_path: str) -> Any:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        try:
            with open(file_path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load json file {file_path}: {e}")
            raise ValueError(f"Malformed JSON configuration file {file_path}: {e}")

    def get_defaults(self) -> Dict[str, Any]:
        return self.defaults

    def get_food_groups(self) -> Dict[str, Any]:
        return self.food_groups

    def get_exact_foods(self) -> Dict[str, Any]:
        return self.exact_foods

    def get_aliases(self) -> Dict[str, Any]:
        return self.aliases

    def get_restaurant_aliases(self) -> Dict[str, Any]:
        return self.restaurant_aliases

    def get_patterns(self) -> List[Dict[str, Any]]:
        return self.patterns

    def get_version(self) -> str:
        return self.version
