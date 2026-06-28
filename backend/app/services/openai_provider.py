import logging
from typing import List, Dict, Any
from openai import OpenAI
from pydantic import BaseModel, Field
from app.core.config import settings
from app.services.food_ai_provider import FoodAIProvider
from app.core.enums import (
    ProteinLevel, CarbLevel, FatLevel, FiberLevel, SugarLevel, SodiumLevel,
    ProcessingLevel, CookingMethod, MealType, ConfidenceLevel
)

logger = logging.getLogger(__name__)

class SingleFoodClassificationSchema(BaseModel):
    normalized_food_name: str = Field(..., description="The normalized name of the food item being classified from the input list.")
    canonical_name: str = Field(..., description="Standardized name of the food item.")
    protein_level: ProteinLevel
    carb_level: CarbLevel
    fat_level: FatLevel
    fiber_level: FiberLevel
    sugar_level: SugarLevel
    sodium_level: SodiumLevel
    cooking_method: CookingMethod
    processing_level: ProcessingLevel
    protein_source: str = Field(..., description="Primary protein source, e.g., Chicken, Paneer, Lentil, Eggs, Dairy, Beef, Fish, None.")
    meal_type: MealType
    cuisine: str = Field(..., description="Cuisine type, e.g., North Indian, Italian, Chinese, American, Mexican.")
    confidence_level: ConfidenceLevel
    confidence_score: float = Field(..., description="Confidence score between 0.0 and 1.0.")
    classification_reason: str = Field(..., description="Concise explanation suitable for display to the user.")

class BatchFoodClassificationResponse(BaseModel):
    classifications: List[SingleFoodClassificationSchema]

class OpenAIProvider(FoodAIProvider):
    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY environment variable is not set.")
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self._provider_version = "openai-v1"
        self._prompt_version = "food-prompt-v1"

    @property
    def provider_version(self) -> str:
        return self._provider_version

    @property
    def prompt_version(self) -> str:
        return self._prompt_version

    def classify_foods_batch(self, food_names: List[str], model: str = "gpt-4o-mini") -> List[Dict[str, Any]]:
        """
        Classify multiple food items using OpenAI's Structured Outputs Responses API.
        Retries once on error.
        """
        if not food_names:
            return []

        system_prompt = (
            "You are an expert nutritionist assistant. For the list of food items provided, estimate the qualitative "
            "characteristics for a typical restaurant serving of each food item.\n"
            "CRITICAL INSTRUCTIONS:\n"
            "- You must NOT estimate exact calories, grams, or serving sizes.\n"
            "- You must NOT assume proprietary restaurant recipes or infer hidden ingredients.\n"
            "- When uncertainty exists, provide conservative qualitative estimates and lower confidence.\n"
            "- Choose qualitative values matching the schema enums.\n"
            "- Provide a concise, clear explanation in classification_reason.\n"
            "- Do NOT judge whether a food is healthy, unhealthy, or junk food."
        )
        
        user_prompt = f"Classify the following food items: {food_names}"
        
        attempts = 2
        for attempt in range(attempts):
            try:
                response = self.client.beta.chat.completions.parse(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    response_format=BatchFoodClassificationResponse,
                    temperature=0.0
                )
                
                parsed_data = response.choices[0].message.parsed
                if parsed_data is None:
                    refusal = response.choices[0].message.refusal
                    if refusal:
                        raise ValueError(f"OpenAI refused classification: {refusal}")
                    raise ValueError("Failed to parse batch food classifications response.")
                
                # Convert results to list of dicts to encapsulate Pydantic models
                results = []
                for item in parsed_data.classifications:
                    results.append(item.model_dump())
                return results
                
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} failed for batch food classification: {e}")
                if attempt == attempts - 1:
                    raise e
