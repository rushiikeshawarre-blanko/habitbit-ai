from abc import ABC, abstractmethod
from typing import List, Dict, Any

class FoodAIProvider(ABC):
    @property
    @abstractmethod
    def provider_version(self) -> str:
        """Return the identifier version of this provider."""
        pass

    @property
    @abstractmethod
    def prompt_version(self) -> str:
        """Return the version identifier of the prompts used by this provider."""
        pass

    @abstractmethod
    def classify_foods_batch(self, food_names: List[str]) -> List[Dict[str, Any]]:
        """
        Classify a batch of food names.
        Returns a list of dictionaries with structure matching SingleFoodClassificationSchema.
        """
        pass
