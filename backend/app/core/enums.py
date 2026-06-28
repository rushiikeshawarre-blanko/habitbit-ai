from enum import Enum

class ProteinLevel(str, Enum):
    VERY_LOW = "Very Low"
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"

class CarbLevel(str, Enum):
    VERY_LOW = "Very Low"
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"

class FatLevel(str, Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"

class FiberLevel(str, Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"

class SugarLevel(str, Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"

class SodiumLevel(str, Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"

class ProcessingLevel(str, Enum):
    MINIMAL = "Minimal"
    PROCESSED = "Processed"
    ULTRA_PROCESSED = "Ultra Processed"

class CookingMethod(str, Enum):
    RAW = "Raw"
    BOILED = "Boiled"
    STEAMED = "Steamed"
    GRILLED = "Grilled"
    ROASTED = "Roasted"
    BAKED = "Baked"
    STIR_FRIED = "Stir Fried"
    DEEP_FRIED = "Deep Fried"

class MealType(str, Enum):
    BREAKFAST = "Breakfast"
    LUNCH = "Lunch"
    DINNER = "Dinner"
    SNACK = "Snack"
    DESSERT = "Dessert"
    BEVERAGE = "Beverage"

class ClassificationStatus(str, Enum):
    PENDING = "Pending"
    COMPLETED = "Completed"
    FAILED = "Failed"
    NEEDS_REVIEW = "Needs Review"

class ConfidenceLevel(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

class HealthCategory(str, Enum):
    HEALTHY = "Healthy"
    MODERATELY_HEALTHY = "Moderately Healthy"
    JUNK_FOOD = "Junk Food"
    SUPER_JUNK_FOOD = "Super Junk Food"

