from abc import ABC, abstractmethod
from typing import Dict, Any, List

class KnowledgeProvider(ABC):
    @abstractmethod
    def get_defaults(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_food_groups(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_exact_foods(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_aliases(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_restaurant_aliases(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_patterns(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_version(self) -> str:
        pass
