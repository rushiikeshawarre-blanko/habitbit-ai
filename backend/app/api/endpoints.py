import os
import shutil
import tempfile
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Header, BackgroundTasks
from pydantic import BaseModel
from app.services.parser import parse_json_history, parse_csv_history, parse_raw_text, ParsedOrder
from app.services.ai_analyzer import compute_order_analytics
from app.services.chatbot import ask_diet_assistant, ChatMessage

router = APIRouter()

from app.api.gmail import router as gmail_router
router.include_router(gmail_router, prefix="/gmail", tags=["gmail"])

class TextUploadRequest(BaseModel):
    text: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    profile: Dict[str, Any]

@router.post("/upload")
async def upload_order_history(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None)
):
    """
    Handle order history uploads.
    Accepts either an uploaded file (JSON/CSV) or raw copy-pasted text.
    """
    parsed_orders: List[ParsedOrder] = []
    
    if file:
        filename = file.filename or ""
        content_bytes = await file.read()
        content = content_bytes.decode("utf-8", errors="ignore")
        
        if filename.endswith(".json"):
            parsed_orders = parse_json_history(content)
        elif filename.endswith(".csv"):
            # Write to a temporary file for pandas to read
            # Create temp file inside the workspace for safety
            workspace_temp_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scratch")
            os.makedirs(workspace_temp_dir, exist_ok=True)
            
            with tempfile.NamedTemporaryFile(dir=workspace_temp_dir, suffix=".csv", delete=False) as tmp:
                tmp.write(content_bytes)
                tmp_path = tmp.name
                
            try:
                parsed_orders = parse_csv_history(tmp_path)
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload .json or .csv files.")
            
    elif text:
        parsed_orders = parse_raw_text(text)
    else:
        raise HTTPException(status_code=400, detail="No data provided. Upload a file or paste order history text.")
        
    if not parsed_orders:
        raise HTTPException(
            status_code=422, 
            detail="Could not extract any valid orders from the provided data. Please ensure the format matches Zomato or Swiggy exports."
        )
        
    # Analyze parsed orders
    try:
        analytics = compute_order_analytics(parsed_orders)
        return analytics
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.post("/chat")
async def chat_with_dietitian(payload: ChatRequest):
    """
    Interact with the Diet Assistant chatbot using context of user's food habits.
    """
    try:
        response_text = ask_diet_assistant(payload.messages, payload.profile)
        return {"response": response_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat assistant failed: {str(e)}")

@router.get("/orders")
async def get_parsed_orders(
    background_tasks: BackgroundTasks,
    x_user_email: str = Header(...)
):
    """
    Get all parsed restaurant orders with nested items for the current user.
    """
    import logging
    import time
    from datetime import datetime
    from app.services.supabase_client import SupabaseClient
    from app.services.food_normalizer import normalize_food_name
    
    logger = logging.getLogger(__name__)
    start_time = time.time()
    
    supabase_client = SupabaseClient()
    
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
        
    try:
        orders = await supabase_client.get_orders(user["id"])
        orders_loaded = len(orders)
        
        # 1. Collect all unique raw food names
        unique_raw_names = set()
        for o in orders:
            for item in o.get("order_items", []):
                if item.get("item_name"):
                    unique_raw_names.add(item["item_name"])
                    
        # 2. Normalize and map to raw names
        normalized_to_raw = {}
        for raw_name in unique_raw_names:
            norm_name = normalize_food_name(raw_name)
            if norm_name:
                normalized_to_raw[norm_name] = raw_name
                
        unique_normalized_names = list(normalized_to_raw.keys())
        
        # 3. Batch fetch classifications
        classifications_dict = {}
        if unique_normalized_names:
            classifications_dict = await supabase_client.get_food_classifications_batch(unique_normalized_names)
            
        hits = 0
        misses = 0
        
        # Format for frontend compatibility
        formatted_orders = []
        for o in orders:
            # Format order items
            items_list = []
            for item in o.get("order_items", []):
                raw_name = item.get("item_name") or ""
                norm_name = normalize_food_name(raw_name)
                
                class_record = classifications_dict.get(norm_name)
                
                classification_obj = None
                categories = []
                
                # Check status
                status = "Pending"
                if class_record:
                    status = class_record.get("status", "Completed")
                    
                if class_record and status == "Completed":
                    hits += 1
                    classification_obj = {
                        "status": "Completed",
                        "health_category": class_record.get("health_category"),
                        "health_score": class_record.get("health_score"),
                        "food_group": class_record.get("food_group"),
                        "dietary_tags": class_record.get("dietary_tags") or [],
                        "knowledge_confidence": float(class_record.get("knowledge_confidence")) if class_record.get("knowledge_confidence") is not None else 0.30,
                        "protein_level": class_record.get("protein_level"),
                        "processing_level": class_record.get("processing_level")
                    }
                    if class_record.get("health_category"):
                        categories.append(class_record["health_category"])
                    if class_record.get("food_group"):
                        categories.append(class_record["food_group"])
                    if class_record.get("dietary_tags"):
                        categories.extend(class_record["dietary_tags"])
                elif class_record and status == "Failed":
                    hits += 1
                    classification_obj = {
                        "status": "Failed",
                        "health_category": None,
                        "health_score": None,
                        "food_group": None,
                        "dietary_tags": [],
                        "knowledge_confidence": 0.0,
                        "protein_level": None,
                        "processing_level": None
                    }
                else:
                    # Missing in db or explicitly pending/stuck
                    misses += 1
                    classification_obj = {
                        "status": "Pending",
                        "health_category": None,
                        "health_score": None,
                        "food_group": None,
                        "dietary_tags": [],
                        "knowledge_confidence": 0.0,
                        "protein_level": None,
                        "processing_level": None
                    }
                    
                items_list.append({
                    "name": raw_name,
                    "quantity": item.get("quantity", 1),
                    "price": float(item.get("item_price")) if item.get("item_price") is not None else None,
                    "classification": classification_obj,
                    "categories": categories,
                    "status": status
                })
                
            # Parse date/time
            order_date = ""
            order_time = ""
            if o.get("ordered_at"):
                try:
                    dt = datetime.fromisoformat(o["ordered_at"].replace("Z", "+00:00"))
                    order_date = dt.strftime("%Y-%m-%d")
                    order_time = dt.strftime("%H:%M")
                except Exception:
                    order_date = o["ordered_at"][:10] if o["ordered_at"] else ""
                    order_time = "12:00"
                    
            formatted_orders.append({
                "id": o.get("id"),
                "order_id": o.get("order_number") or o.get("gmail_message_id"),
                "restaurant_name": o.get("restaurant_name") or "Unknown Restaurant",
                "source": o.get("platform"), # e.g. "Swiggy" or "Zomato"
                "order_date": order_date,
                "order_time": order_time,
                "order_total": float(o.get("total_amount")) if o.get("total_amount") is not None else 0.0,
                "items": items_list,
                "parsed": o.get("parsed", False)
            })
            
        processing_time_ms = (time.time() - start_time) * 1000
        
        logger.debug(f"Orders Loaded: {orders_loaded}")
        logger.debug(f"Unique Foods: {len(unique_normalized_names)}")
        logger.debug(f"Classification Hits: {hits}")
        logger.debug(f"Classification Misses: {misses}")
        logger.debug(f"Total Processing Time: {processing_time_ms:.2f} ms")
        
        # Trigger dynamic background classification for any missed items (self-healing mechanism)
        import sys
        if misses > 0 and "pytest" not in sys.modules:
            from app.api.gmail import run_user_classification_pipeline, active_classification_users, active_ingestion_users
            if user["id"] not in active_classification_users and user["id"] not in active_ingestion_users:
                background_tasks.add_task(run_user_classification_pipeline, user["id"], user["email"])
            
        return formatted_orders
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/orders/classify-foods")
async def classify_user_foods(
    dry_run: bool = False,
    x_user_email: str = Header(...)
):
    """
    Classify parsed order items for the authenticated user and cache results.
    Supports dry_run to simulate the pipeline without database persistence.
    """
    from app.services.supabase_client import SupabaseClient
    from app.services.food_classifier_service import FoodClassifierService

    supabase_client = SupabaseClient()
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")

    try:
        orders = await supabase_client.get_orders(user["id"])
        
        # Extract raw food names from nested items
        raw_food_names = []
        for order in orders:
            for item in order.get("order_items", []):
                name = item.get("item_name")
                if name:
                    raw_food_names.append(name)
                    
        classifier_service = FoodClassifierService(supabase_client=supabase_client)
        result = await classifier_service.classify_foods(raw_food_names, dry_run=dry_run)
        return result["metrics"]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Classification pipeline error: {str(e)}")

@router.post("/orders/classify-health")
async def classify_user_health(
    force_reclassify: bool = False,
    x_user_email: str = Header(...)
):
    """
    Run the HabitBite Health scoring engine on the user's food items.
    Updates the database cache with computed categories, scores, and factors.
    """
    import time
    from datetime import datetime, timezone
    from app.services.supabase_client import SupabaseClient
    from app.services.food_normalizer import normalize_food_name
    from app.services.health_rule_engine import HealthRuleEngine
    from app.core.health_rules import HealthRulesConfig
    from app.core.enums import HealthCategory

    start_time = time.perf_counter()
    
    supabase_client = SupabaseClient()
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")

    try:
        orders = await supabase_client.get_orders(user["id"])
        
        # 1. Gather all unique normalized food names from order items
        normalized_names = set()
        for order in orders:
            for item in order.get("order_items", []):
                name = item.get("item_name")
                if name:
                    norm = normalize_food_name(name)
                    if norm:
                        normalized_names.add(norm)
                        
        unique_names_list = list(normalized_names)
        
        if not unique_names_list:
            return {
                "foods_processed": 0,
                "healthy": 0,
                "moderately_healthy": 0,
                "junk_food": 0,
                "super_junk_food": 0,
                "processing_time_ms": int((time.perf_counter() - start_time) * 1000)
            }

        # 2. Batch fetch matching descriptive food classifications from DB
        cached_classifications = await supabase_client.get_food_classifications_batch(unique_names_list)
        
        health_engine = HealthRuleEngine()
        current_rule_ver = HealthRulesConfig.get_rule_version()
        current_enrichment_ver = health_engine.knowledge_resolver.enrichment_version
        
        records_to_save = []
        final_health_mapping = {}
        
        # 3. Process each classification through the rule engine
        for norm_name in unique_names_list:
            record = cached_classifications.get(norm_name)
            if not record or record.get("status") != "Completed":
                # Skip items that have not been classified by AI yet
                continue
                
            # Check if health score and knowledge enrichment are already up to date
            has_valid_health = (
                record.get("health_category") is not None and
                record.get("rule_version") == current_rule_ver and
                record.get("enrichment_version") == current_enrichment_ver and
                not force_reclassify
            )
            
            if has_valid_health:
                # Use existing cached health classification
                final_health_mapping[norm_name] = record
            else:
                # Evaluate using Health Engine (this does the enrichment in-memory automatically if needed)
                health_output = health_engine.evaluate_health(record)
                
                # Merge health and knowledge outputs into the record structure
                updated_record = record.copy()
                updated_record.update({
                    "health_category": health_output["health_category"].value if hasattr(health_output["health_category"], "value") else str(health_output["health_category"]),
                    "health_score": health_output["health_score"],
                    "health_reason": health_output["health_reason"],
                    "positive_factors": health_output["positive_factors"],
                    "negative_factors": health_output["negative_factors"],
                    "rule_version": health_output["rule_version"],
                    "scoring_version": health_output["scoring_version"],
                    
                    # Knowledge fields
                    "food_group": health_output["food_group"],
                    "glycemic_load": health_output["glycemic_load"],
                    "fat_quality": health_output["fat_quality"],
                    "fruit_vegetable_percentage": health_output["fruit_vegetable_percentage"],
                    "beverage_type": health_output["beverage_type"],
                    "nova_group": health_output["nova_group"],
                    "enrichment_version": health_output["enrichment_version"],
                    "enriched_at": datetime.now(timezone.utc).isoformat(),
                    "health_classified_at": datetime.now(timezone.utc).isoformat(),
                    
                    # Principal resolver fields
                    "knowledge_source": health_output["knowledge_source"],
                    "knowledge_confidence": health_output["knowledge_confidence"],
                    "dietary_tags": health_output["dietary_tags"],
                    "primary_ingredient": health_output["primary_ingredient"],
                    "secondary_ingredients": health_output["secondary_ingredients"],
                    "cuisine": health_output["cuisine"],
                    "meal_type": health_output["meal_type"]
                })
                
                records_to_save.append(updated_record)
                final_health_mapping[norm_name] = updated_record

        # 4. Save updated classifications in bulk
        if records_to_save:
            await supabase_client.save_food_classifications_bulk(records_to_save)
            
        # 5. Compute summary metrics based on unique foods processed
        healthy_count = 0
        mod_healthy_count = 0
        junk_count = 0
        super_junk_count = 0
        
        for record in final_health_mapping.values():
            cat = record.get("health_category")
            if cat == HealthCategory.HEALTHY.value:
                healthy_count += 1
            elif cat == HealthCategory.MODERATELY_HEALTHY.value:
                mod_healthy_count += 1
            elif cat == HealthCategory.JUNK_FOOD.value:
                junk_count += 1
            elif cat == HealthCategory.SUPER_JUNK_FOOD.value:
                super_junk_count += 1
                
        processing_time = int((time.perf_counter() - start_time) * 1000)
        
        return {
            "foods_processed": len(final_health_mapping),
            "healthy": healthy_count,
            "moderately_healthy": mod_healthy_count,
            "junk_food": junk_count,
            "super_junk_food": super_junk_count,
            "processing_time_ms": processing_time
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health intelligence pipeline error: {str(e)}")

@router.post("/orders/backfill-knowledge")
async def backfill_food_knowledge():
    """
    Backfill legacy food classifications with the current FoodKnowledgeResolver metadata.
    """
    import time
    import httpx
    from datetime import datetime, timezone
    from app.services.supabase_client import SupabaseClient
    from app.services.food_knowledge_resolver import FoodKnowledgeResolver
    
    start_time = time.perf_counter()
    supabase_client = SupabaseClient()
    resolver = FoodKnowledgeResolver()
    current_ver = resolver.enrichment_version
    
    total_records = 0
    updated = 0
    skipped = 0
    failed = 0
    
    try:
        # 1. Fetch all classifications
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{supabase_client.url}/rest/v1/food_classifications",
                headers=supabase_client.headers
            )
            resp.raise_for_status()
            records = resp.json() if resp.text.strip() else []
            
        total_records = len(records)
        records_to_update = []
        
        for rec in records:
            # 2. Check if already enriched with current version
            if rec.get("knowledge_version") == current_ver:
                skipped += 1
                continue
                
            try:
                # 3. Re-run resolver on the record
                enriched = resolver.enrich_food(rec)
                
                updated_rec = {
                    "id": rec["id"],
                    "raw_food_name": rec.get("raw_food_name") or rec["normalized_food_name"],
                    "normalized_food_name": rec["normalized_food_name"],
                    "confidence_level": rec.get("confidence_level") or "High",
                    "status": rec.get("status") or "Completed",
                    
                    # Persist knowledge fields
                    "food_group": enriched.get("food_group"),
                    "glycemic_load": enriched.get("glycemic_load"),
                    "fat_quality": enriched.get("fat_quality"),
                    "nova_group": enriched.get("nova_group"),
                    "dietary_tags": enriched.get("dietary_tags"),
                    "primary_ingredient": enriched.get("primary_ingredient"),
                    "secondary_ingredients": enriched.get("secondary_ingredients"),
                    "knowledge_source": enriched.get("knowledge_source"),
                    "knowledge_confidence": enriched.get("knowledge_confidence"),
                    "knowledge_version": enriched.get("enrichment_version"),
                    "enriched_at": datetime.now(timezone.utc).isoformat()
                }
                records_to_update.append(updated_rec)
                updated += 1
            except Exception as e:
                failed += 1
                
        # 4. Save updated classifications in bulk
        if records_to_update:
            await supabase_client.save_food_classifications_bulk(records_to_update)
            
        processing_time = int((time.perf_counter() - start_time) * 1000)
        
        return {
            "total_records": total_records,
            "updated": updated,
            "skipped": skipped,
            "failed": failed,
            "processing_time_ms": processing_time
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Backfill pipeline error: {str(e)}")


