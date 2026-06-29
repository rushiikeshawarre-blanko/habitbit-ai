import time
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any
import uuid

from app.services.supabase_client import SupabaseClient
from app.services.food_normalizer import normalize_food_name
from app.services.food_ai_provider import FoodAIProvider
from app.services.openai_provider import OpenAIProvider
from app.core.enums import ClassificationStatus

logger = logging.getLogger(__name__)

class FoodClassifierService:
    def __init__(self, supabase_client: SupabaseClient = None, provider: FoodAIProvider = None):
        self.supabase_client = supabase_client or SupabaseClient()
        self.provider = provider or OpenAIProvider()

    async def classify_foods(
        self, 
        raw_food_names: List[str], 
        dry_run: bool = False, 
        force_reclassify: bool = False
    ) -> Dict[str, Any]:
        """
        Classifies a batch of raw food names.
        Optimized with batch database lookups, batch upserts, and detailed performance instrumentation.
        """
        total_start = time.perf_counter()
        
        metrics = {
            "total_items": len(raw_food_names),
            "unique_items": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "api_calls": 0,
            "newly_classified": 0,
            "failed": 0,
            "processing_time_ms": 0
        }
        
        if not raw_food_names:
            metrics["processing_time_ms"] = int((time.perf_counter() - total_start) * 1000)
            logger.info(f"Total: {metrics['processing_time_ms']} ms")
            return {
                "metrics": metrics,
                "classifications": []
            }

        # 1. Normalization Timing & Stability Validation
        norm_start = time.perf_counter()
        
        # Mapping normalized name -> raw names
        normalized_to_raw = {}
        for raw_name in raw_food_names:
            if not raw_name:
                continue
            norm_name = normalize_food_name(raw_name)
            if norm_name:
                # Verify deterministic stability using assertions
                assert norm_name == normalize_food_name(norm_name), f"Normalization stability failure! raw={repr(raw_name)}, norm={repr(norm_name)}"
                if norm_name not in normalized_to_raw:
                    normalized_to_raw[norm_name] = []
                normalized_to_raw[norm_name].append(raw_name)

        unique_normalized_names = list(normalized_to_raw.keys())
        metrics["unique_items"] = len(unique_normalized_names)
        
        norm_time = int((time.perf_counter() - norm_start) * 1000)
        logger.info(f"Normalization: {norm_time} ms")

        # 2. Batch Cache Lookup Timing
        lookup_start = time.perf_counter()
        
        from app.core.config import settings

        cached_map = {}
        if not force_reclassify and unique_normalized_names:
            try:
                cached_map = await self.supabase_client.get_food_classifications_batch(unique_normalized_names)
            except Exception as e:
                logger.error(f"Error fetching batch cache: {e}")

        final_classifications = {}
        uncached_normalized_names = []
        cached_found_names = []

        # Populate metrics per unique normalized item
        for norm_name in unique_normalized_names:
            cached_record = cached_map.get(norm_name)
            
            raw_representatives = normalized_to_raw[norm_name]
            repr_raw = raw_representatives[0]
            
            is_hit = cached_record is not None and cached_record.get("status") == ClassificationStatus.COMPLETED.value
            
            is_pending = cached_record is not None and cached_record.get("status") == "Pending"
            if is_pending:
                pending_time_str = cached_record.get("classified_at") or cached_record.get("updated_at")
                if pending_time_str:
                    try:
                        pending_time = datetime.fromisoformat(pending_time_str.replace("Z", "+00:00"))
                        delta = datetime.now(timezone.utc) - pending_time
                        if delta.total_seconds() > settings.CLASSIFICATION_PENDING_TIMEOUT_MINUTES * 60:
                            is_pending = False # timeout! treat as miss
                            logger.warning(f"Pending classification for {norm_name} timed out. Retrying.")
                    except Exception as parse_err:
                        is_pending = False
                        
            is_failed = cached_record is not None and cached_record.get("status") == ClassificationStatus.FAILED.value
            if is_failed:
                failed_time_str = cached_record.get("classified_at") or cached_record.get("updated_at")
                if failed_time_str:
                    try:
                        failed_time = datetime.fromisoformat(failed_time_str.replace("Z", "+00:00"))
                        delta = datetime.now(timezone.utc) - failed_time
                        if delta.total_seconds() > 24 * 3600:
                            is_failed = False # retry!
                            logger.info(f"Failed classification for {norm_name} is older than 24 hours. Retrying.")
                    except Exception as parse_err:
                        is_failed = False

            logger.debug(
                f"Cache Verification - Raw: {repr(repr_raw)} | Normalized: {repr(norm_name)} | "
                f"Status: {'HIT' if is_hit else 'PENDING' if is_pending else 'FAILED' if is_failed else 'MISS'}"
            )
            
            if is_hit:
                metrics["cache_hits"] += 1
                cached_found_names.append(norm_name)
                # Verify cache key consistency
                assert cached_record["normalized_food_name"] == norm_name, f"Cache key consistency failure! Expected {repr(norm_name)}, got {repr(cached_record['normalized_food_name'])}"
                final_classifications[norm_name] = cached_record
            elif is_pending or is_failed:
                metrics["cache_hits"] += 1
                cached_found_names.append(norm_name)
                final_classifications[norm_name] = cached_record
            else:
                metrics["cache_misses"] += 1
                uncached_normalized_names.append(norm_name)
                
        lookup_time = int((time.perf_counter() - lookup_start) * 1000)
        logger.info(f"Cache lookup: {lookup_time} ms")

        # 3. Call AI Provider for cache misses
        openai_time = 0
        save_time = 0
        
        foods_sent = []
        foods_returned = []
        foods_saved = []

        if uncached_normalized_names:
            metrics["api_calls"] = 1
            foods_sent = uncached_normalized_names.copy()
            
            logger.info(f"OpenAI Batching - Batch size: {len(foods_sent)} | Number of OpenAI requests: 1")
            
            # Save Pending placeholders to database first to lock them
            pending_records = []
            for norm_name in uncached_normalized_names:
                pending_records.append({
                    "id": str(uuid.uuid4()),
                    "raw_food_name": normalized_to_raw[norm_name][0],
                    "normalized_food_name": norm_name,
                    "status": "Pending",
                    "confidence_level": "Low",
                    "classified_at": datetime.now(timezone.utc).isoformat()
                })
            
            if not dry_run:
                try:
                    await self.supabase_client.save_food_classifications_bulk(pending_records)
                    logger.info(f"Persisted {len(pending_records)} pending placeholders in database.")
                except Exception as e:
                    logger.error(f"Failed to save pending placeholders: {e}")

            # OpenAI Request Timing
            ai_start = time.perf_counter()
            try:
                provider_results = self.provider.classify_foods_batch(uncached_normalized_names)
                openai_time = int((time.perf_counter() - ai_start) * 1000)
                logger.info(f"OpenAI: {openai_time} ms")
                logger.info(f"Provider execution time: {openai_time} ms")
                
                provider_results_map = {
                    res["normalized_food_name"]: res for res in provider_results if "normalized_food_name" in res
                }
                
                records_to_save = []
                
                for idx, norm_name in enumerate(uncached_normalized_names):
                    matching_result = None
                    if norm_name in provider_results_map:
                        matching_result = provider_results_map[norm_name]
                    else:
                        for k, v in provider_results_map.items():
                            if k.lower() == norm_name.lower():
                                matching_result = v
                                break
                    
                    if not matching_result and idx < len(provider_results):
                        matching_result = provider_results[idx]
                    
                    if matching_result:
                        prov_norm_name = matching_result.get("normalized_food_name")
                        foods_returned.append(prov_norm_name or norm_name)
                        
                        if prov_norm_name != norm_name:
                            logger.warning(
                                f"Name mismatch detected: Provider returned normalized name {repr(prov_norm_name)} "
                                f"for deterministic normalizer name {repr(norm_name)}."
                            )
                        
                        classification_record = {
                            "id": str(uuid.uuid4()),
                            "raw_food_name": normalized_to_raw[norm_name][0],
                            "normalized_food_name": norm_name, # source of truth is deterministic normalizer output
                            "canonical_name": matching_result.get("canonical_name") or norm_name,
                            "protein_level": matching_result.get("protein_level"),
                            "carb_level": matching_result.get("carb_level"),
                            "fat_level": matching_result.get("fat_level"),
                            "fiber_level": matching_result.get("fiber_level"),
                            "sugar_level": matching_result.get("sugar_level"),
                            "sodium_level": matching_result.get("sodium_level"),
                            "cooking_method": matching_result.get("cooking_method"),
                            "processing_level": matching_result.get("processing_level"),
                            "protein_source": matching_result.get("protein_source"),
                            "meal_type": matching_result.get("meal_type"),
                            "cuisine": matching_result.get("cuisine"),
                            "confidence_level": matching_result.get("confidence_level"),
                            "confidence_score": matching_result.get("confidence_score"),
                            "classification_reason": matching_result.get("classification_reason"),
                            "status": ClassificationStatus.COMPLETED.value,
                            "schema_version": "v1",
                            "provider_version": self.provider.provider_version,
                            "prompt_version": self.provider.prompt_version,
                            "model": "gpt-4o-mini",
                            "classified_at": datetime.now(timezone.utc).isoformat()
                        }
                        
                        # Assert database key matches lookup normalized name key exactly
                        assert classification_record["normalized_food_name"] == norm_name, f"Save key mismatch! Expected {repr(norm_name)}, got {repr(classification_record['normalized_food_name'])}"
                        
                        records_to_save.append(classification_record)
                        metrics["newly_classified"] += 1
                        foods_saved.append(norm_name)
                    else:
                        logger.error(f"Provider failed to return classification for uncached item: {repr(norm_name)}")
                        metrics["failed"] += 1
                        
                        failed_record = {
                            "id": str(uuid.uuid4()),
                            "raw_food_name": normalized_to_raw[norm_name][0],
                            "normalized_food_name": norm_name,
                            "status": ClassificationStatus.FAILED.value,
                            "schema_version": "v1",
                            "provider_version": self.provider.provider_version,
                            "prompt_version": self.provider.prompt_version,
                            "confidence_level": "Low",
                            "classified_at": datetime.now(timezone.utc).isoformat()
                        }
                        records_to_save.append(failed_record)
                        foods_saved.append(norm_name)

                # Batch Database Save Timing
                if not dry_run and records_to_save:
                    save_start = time.perf_counter()
                    try:
                        saved_records = await self.supabase_client.save_food_classifications_bulk(records_to_save)
                        save_time = int((time.perf_counter() - save_start) * 1000)
                        logger.info(f"Bulk save: {save_time} ms")
                        
                        saved_map = {rec["normalized_food_name"]: rec for rec in saved_records}
                        for r in records_to_save:
                            name = r["normalized_food_name"]
                            final_classifications[name] = saved_map.get(name, r)
                    except Exception as db_err:
                        logger.error(f"Failed to persist batch classifications: {db_err}")
                        for r in records_to_save:
                            final_classifications[r["normalized_food_name"]] = r
                else:
                    for r in records_to_save:
                        final_classifications[r["normalized_food_name"]] = r

            except Exception as e:
                logger.error(f"Batch food classification API error: {e}")
                failed_records = []
                for norm_name in uncached_normalized_names:
                    metrics["failed"] += 1
                    failed_record = {
                        "id": str(uuid.uuid4()),
                        "raw_food_name": normalized_to_raw[norm_name][0],
                        "normalized_food_name": norm_name,
                        "status": ClassificationStatus.FAILED.value,
                        "schema_version": "v1",
                        "provider_version": self.provider.provider_version,
                        "prompt_version": self.provider.prompt_version,
                        "confidence_level": "Low",
                        "classified_at": datetime.now(timezone.utc).isoformat()
                    }
                    failed_records.append(failed_record)
                    final_classifications[norm_name] = failed_record

                if not dry_run and failed_records:
                    try:
                        await self.supabase_client.save_food_classifications_bulk(failed_records)
                        logger.info(f"Persisted {len(failed_records)} failed statuses in database.")
                    except Exception as db_err:
                        logger.error(f"Failed to persist batch failed classifications: {db_err}")

        # 4. Response Merge & Verification
        response_classifications = []
        for raw_name in raw_food_names:
            if not raw_name:
                continue
            norm_name = normalize_food_name(raw_name)
            if norm_name in final_classifications:
                item_record = final_classifications[norm_name].copy()
                
                # Assert consistency in casing and whitespace in response merge
                assert item_record["normalized_food_name"] == norm_name, f"Response merge key mismatch! Expected {repr(norm_name)}, got {repr(item_record['normalized_food_name'])}"
                
                item_record["raw_food_name"] = raw_name
                response_classifications.append(item_record)

        total_time = int((time.perf_counter() - total_start) * 1000)
        metrics["processing_time_ms"] = total_time
        logger.info(f"Total: {total_time} ms")
        
        # Cache Verification Logging
        logger.debug(f"Request Cache Summary - Unique normalized foods: {unique_normalized_names}")
        logger.debug(f"Request Cache Summary - Cached items found: {cached_found_names}")
        logger.debug(f"Request Cache Summary - Foods sent to OpenAI: {foods_sent}")
        logger.debug(f"Request Cache Summary - Foods returned: {foods_returned}")
        logger.debug(f"Request Cache Summary - Foods saved: {foods_saved}")
        
        return {
            "metrics": metrics,
            "classifications": response_classifications
        }
