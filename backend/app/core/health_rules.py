import os
import json
import logging

logger = logging.getLogger(__name__)

# File paths
CORE_DIR = os.path.dirname(os.path.abspath(__file__))
HEALTH_RULES_PATH = os.path.join(CORE_DIR, "health_rules.json")

class HealthRulesConfig:
    _cached_config = None

    @classmethod
    def get_config(cls) -> dict:
        if cls._cached_config is None:
            cls.load_config()
        return cls._cached_config

    @classmethod
    def load_config(cls) -> dict:
        if os.path.exists(HEALTH_RULES_PATH):
            try:
                with open(HEALTH_RULES_PATH, "r") as f:
                    cls._cached_config = json.load(f)
                    return cls._cached_config
            except Exception as e:
                logger.error(f"Failed to read health_rules.json config: {e}")
        
        # Fallback empty config structure to avoid exceptions
        cls._cached_config = {
            "rule_version": "v1.0-fallback",
            "scoring_version": "s1.0-fallback",
            "dimension_weights": {"nutrition": 0.40, "processing": 0.30, "cooking": 0.20, "balance": 0.10},
            "base_dimension_scores": {"nutrition": 50, "processing": 100, "cooking": 100, "balance": 50},
            "category_thresholds": {"Healthy": 80, "Moderately Healthy": 50, "Junk Food": 25, "Super Junk Food": 0},
            "dimension_rules": {"nutrition": [], "processing": [], "cooking": [], "balance": []},
            "constraints": []
        }
        return cls._cached_config

    @classmethod
    def get_weights(cls) -> dict:
        return cls.get_config().get("dimension_weights", {})

    @classmethod
    def get_base_scores(cls) -> dict:
        return cls.get_config().get("base_dimension_scores", {})

    @classmethod
    def get_category_thresholds(cls) -> dict:
        return cls.get_config().get("category_thresholds", {})

    @classmethod
    def get_dimension_rules(cls) -> dict:
        return cls.get_config().get("dimension_rules", {})

    @classmethod
    def get_constraints(cls) -> list:
        return cls.get_config().get("constraints", [])

    @classmethod
    def get_rule_version(cls) -> str:
        return cls.get_config().get("rule_version", "v1.0")

    @classmethod
    def get_scoring_version(cls) -> str:
        return cls.get_config().get("scoring_version", "s1.0")
