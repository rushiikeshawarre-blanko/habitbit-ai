import os
import json
import logging
from typing import List, Dict, Any, Tuple
from pydantic import BaseModel
from app.core.config import settings
from app.services.parser import ParsedOrder

logger = logging.getLogger("habitbite")

CORE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSIFICATION_FILE_PATH = os.path.join(CORE_DIR, "core", "food_classification.json")
RULES_FILE_PATH = os.path.join(CORE_DIR, "core", "nutritionist_rules.json")

# Persistent local cache file inside workspace
CACHE_FILE_PATH = os.path.join(CORE_DIR, "core", "food_cache.json")

def load_food_classification() -> Dict[str, List[str]]:
    """Load pre-classified dish mappings from classification file."""
    if os.path.exists(CLASSIFICATION_FILE_PATH):
        try:
            with open(CLASSIFICATION_FILE_PATH, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading food classification config: {e}")
    return {}

def load_nutritionist_rules() -> Dict[str, float]:
    """Load nutritionist scoring rules weights from JSON configuration."""
    if os.path.exists(RULES_FILE_PATH):
        try:
            with open(RULES_FILE_PATH, "r") as f:
                data = json.load(f)
                return data.get("rules", {})
        except Exception as e:
            logger.error(f"Error reading nutritionist rules config: {e}")
            
    # Default fallback rules
    return {
        "healthy": 8.0,
        "high_protein": 10.0,
        "protein": 5.0,
        "balanced": 5.0,
        "fast_food": -6.0,
        "junk_food": -8.0,
        "dessert": -5.0,
        "sugary_beverage": -4.0
    }

def load_local_cache() -> Dict[str, List[str]]:
    """Load cached classifications from file."""
    if os.path.exists(CACHE_FILE_PATH):
        try:
            with open(CACHE_FILE_PATH, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading food cache file: {e}")
    return {}

def save_local_cache(cache: Dict[str, List[str]]):
    """Save updated classifications to cache file."""
    try:
        with open(CACHE_FILE_PATH, "w") as f:
            json.dump(cache, f, indent=4)
    except Exception as e:
        logger.error(f"Error writing food cache file: {e}")

def local_fallback_classify(dish_name: str) -> List[str]:
    """Classify a dish name using string heuristics if OpenAI is not configured."""
    name = dish_name.lower()
    tags = []
    
    # 1. Healthy tags
    if any(k in name for k in ["salad", "oats", "sprout", "soup", "boiled", "egg white", "healthy", "sautéed", "fruit", "juice", "detox", "coconut water", "buttermilk"]):
        tags.append("healthy")
        
    # 2. Protein tags
    if any(k in name for k in ["paneer tikka", "chicken tikka", "boiled egg", "egg white", "sprouts", "grilled chicken", "fish tikka"]):
        tags.append("high_protein")
    elif any(k in name for k in ["chicken", "fish", "mutton", "paneer", "tofu", "egg", "soya", "dal", "kebab", "kabab"]):
        tags.append("protein")
        
    # 3. Balanced tags
    if any(k in name for k in ["biryani", "thali", "dosa", "rice", "khichdi", "roti", "phulka", "chapati", "poha", "upma", "idli"]):
        if not any(x in name for x in ["burger", "pizza", "fries", "coke", "dessert"]):
            tags.append("balanced")
            
    # 4. Fast food & Junk food
    if any(k in name for k in ["burger", "pizza", "french fries", "fries", "nuggets", "crispy", "fried", "cheese", "mayo", "roll", "shawarma"]):
        tags.append("fast_food")
        tags.append("junk_food")
    elif any(k in name for k in ["noodles", "chowmein", "manchurian", "fried rice", "spring roll", "momos", "dimsum", "samosa", "vada", "bhature"]):
        tags.append("fast_food")
        
    # 5. Sugary Beverage
    if any(k in name for k in ["coke", "cola", "sprite", "fanta", "pepsi", "shake", "mojito", "soda", "lassi"]):
        if not any(x in name for x in ["zero", "diet", "water"]):
            tags.append("sugary_beverage")
            
    # 6. Dessert
    if any(k in name for k in ["ice cream", "cake", "brownie", "sweet", "gulab jamun", "waffle", "donut", "pastry", "muffin", "dessert", "halwa", "kheer"]):
        tags.append("dessert")
        tags.append("junk_food")
        
    # Default if no tag matched
    if not tags:
        tags.append("balanced")
        
    return list(set(tags))

def classify_dishes(dish_names: List[str]) -> Dict[str, List[str]]:
    """Classify unique dish names into tags using JSON configs, OpenAI, or fallbacks."""
    unique_names = list(set([n.strip() for n in dish_names if n.strip()]))
    if not unique_names:
        return {}
        
    static_db = load_food_classification()
    cache = load_local_cache()
    classified_results = {}
    uncached_names = []
    
    # 1. Fetch from static config or local cache
    for name in unique_names:
        norm_name = name.lower()
        if norm_name in static_db:
            classified_results[name] = static_db[norm_name]
        elif norm_name in cache:
            classified_results[name] = cache[norm_name]
        else:
            uncached_names.append(name)
            
    # 2. Query OpenAI for unknown dishes if key is present
    if uncached_names and settings.OPENAI_API_KEY:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            
            allowed_categories = ["healthy", "high_protein", "protein", "balanced", "fast_food", "junk_food", "dessert", "sugary_beverage"]
            
            batch_size = 25
            for i in range(0, len(uncached_names), batch_size):
                batch = uncached_names[i:i+batch_size]
                
                prompt = (
                    "You are a nutritionist assistant. Categorize the following food dishes by choosing tags from this strict list:\n"
                    f"{json.dumps(allowed_categories)}\n\n"
                    "For each dish, select all tags that apply. E.g., 'Paneer Tikka' gets ['healthy', 'high_protein'], "
                    "'Cheese Burger' gets ['fast_food'], 'Gulab Jamun' gets ['dessert'].\n\n"
                    "Format response as a JSON object mapping EXACT dish names to their list of categories:\n"
                    f"{json.dumps(batch)}"
                )
                
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": "You are a professional nutritionist rules assistant that outputs clean JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1
                )
                
                batch_results = json.loads(response.choices[0].message.content)
                for key, tags in batch_results.items():
                    if isinstance(tags, list):
                        # Filter tags to only include allowed ones
                        cleaned_tags = [t for t in tags if t in allowed_categories]
                        if not cleaned_tags:
                            cleaned_tags = ["balanced"]
                        classified_results[key] = cleaned_tags
                        cache[key.lower()] = cleaned_tags
                    else:
                        classified_results[key] = ["balanced"]
                        cache[key.lower()] = ["balanced"]
                        
            save_local_cache(cache)
        except Exception as e:
            logger.error(f"OpenAI food tagging error: {e}. Falling back to rule heuristics.")
            for name in uncached_names:
                tags = local_fallback_classify(name)
                classified_results[name] = tags
                cache[name.lower()] = tags
            save_local_cache(cache)
    elif uncached_names:
        # Fallback for all uncached
        for name in uncached_names:
            tags = local_fallback_classify(name)
            classified_results[name] = tags
            
    return classified_results

def calculate_score(orders_list: List[Dict[str, Any]], rules: Dict[str, float]) -> float:
    """Helper to calculate the composite Health Score from a list of enriched orders."""
    if not orders_list:
        return 0.0
        
    total_orders = len(orders_list)
    healthy_meals_count = 0
    fast_food_count = 0
    junk_food_count = 0
    dessert_count = 0
    
    total_points = 0.0
    total_items = 0
    
    for order in orders_list:
        has_healthy = False
        has_fast_food = False
        has_junk_food = False
        has_dessert = False
        
        for item in order["items"]:
            # item["categories"] is a list of tags
            tags = item["categories"]
            qty = item["quantity"]
            total_items += qty
            
            # Point calculations
            item_points = sum(rules.get(tag, 0.0) for tag in tags)
            total_points += item_points * qty
            
            if "healthy" in tags:
                has_healthy = True
            if "fast_food" in tags:
                has_fast_food = True
            if "junk_food" in tags:
                has_junk_food = True
            if "dessert" in tags or "sugary_beverage" in tags:
                has_dessert = True
                
        if has_healthy:
            healthy_meals_count += 1
        if has_fast_food:
            fast_food_count += 1
        if has_junk_food:
            junk_food_count += 1
        if has_dessert:
            dessert_count += 1
            
    healthy_ratio = healthy_meals_count / total_orders
    fast_food_ratio = fast_food_count / total_orders
    junk_food_ratio = junk_food_count / total_orders
    dessert_ratio = dessert_count / total_orders
    
    avg_item_points = total_points / total_items if total_items > 0 else 0.0
    
    # Formula combines category ratios and net rules engine points:
    # Baseline of 55 points. Add for healthy ratio, subtract for fast food, junk food, and desserts.
    # Also adjust dynamically based on net rules points.
    health_score = 55.0 + (healthy_ratio * 45.0) - (fast_food_ratio * 35.0) - (junk_food_ratio * 35.0) - (dessert_ratio * 20.0) + (avg_item_points * 1.5)
    
    return max(0.0, min(100.0, round(health_score, 1)))

def compute_order_analytics(orders: List[ParsedOrder]) -> Dict[str, Any]:
    """Compute nutrition-free health intelligence scores and metrics from parsed orders."""
    if not orders:
        return {
            "total_spend": 0.0,
            "total_orders": 0,
            "avg_order_value": 0.0,
            "health_score": 0,
            "protein_score": 0,
            "healthy_unhealthy_ratio": {"healthy": 50, "unhealthy": 50},
            "category_distribution": {},
            "spending_trends": [],
            "weekly_insights": {},
            "top_restaurants": [],
            "top_dishes": [],
            "health_score_breakdown": {"score": 0, "positive_factors": [], "negative_factors": []},
            "late_night_percentage": 0.0,
            "weekend_binge_score": 0,
            "orders_list": []
        }
        
    # 1. Load classifications and rules
    rules = load_nutritionist_rules()
    
    # 2. Extract unique dish names and classify them
    all_dish_names = []
    for order in orders:
        for it in order.items:
            all_dish_names.append(it.name)
            
    classifications = classify_dishes(all_dish_names)
    
    # 3. Build enriched order structure (without calories/macros)
    enriched_orders = []
    total_spend = 0.0
    category_counts = {}
    dish_counts = {}
    restaurant_spend = {}
    restaurant_orders = {}
    
    spending_by_month = {}
    orders_by_month = {}
    
    late_night_orders = 0
    
    for order in orders:
        total_spend += order.order_total
        
        # Monthly timeline grouping
        month_key = order.order_date[:7]
        spending_by_month[month_key] = spending_by_month.get(month_key, 0.0) + order.order_total
        orders_by_month[month_key] = orders_by_month.get(month_key, 0) + 1
        
        # Restaurant grouping
        restaurant_spend[order.restaurant_name] = restaurant_spend.get(order.restaurant_name, 0.0) + order.order_total
        restaurant_orders[order.restaurant_name] = restaurant_orders.get(order.restaurant_name, 0) + 1
        
        # Check Late Night Ordering (10 PM to 4 AM)
        time_str = order.order_time
        try:
            hour = int(time_str.split(":")[0])
            if hour >= 22 or hour < 4:
                late_night_orders += 1
        except Exception:
            pass
            
        # Parse items inside the order
        order_items_detailed = []
        for item in order.items:
            tags = classifications.get(item.name, ["balanced"])
            
            # Count tags
            for t in tags:
                # Map snake_case to human readable for categories
                t_label = t.replace("_", " ").title()
                category_counts[t_label] = category_counts.get(t_label, 0) + item.quantity
                
            dish_counts[item.name] = dish_counts.get(item.name, 0) + item.quantity
            
            order_items_detailed.append({
                "name": item.name,
                "quantity": item.quantity,
                "categories": tags
            })
            
        enriched_orders.append({
            "order_id": order.order_id,
            "source": order.source,
            "restaurant_name": order.restaurant_name,
            "order_date": order.order_date,
            "order_time": order.order_time,
            "order_total": order.order_total,
            "items": order_items_detailed
        })
        
    # Sort orders chronologically for calculations
    enriched_orders.sort(key=lambda x: x["order_date"])
    
    # 4. Calculate Scores
    # Composite Health Score
    health_score_val = calculate_score(enriched_orders, rules)
    
    # Protein Score: Percentage of items that are high_protein or protein
    protein_items = 0
    total_items = 0
    healthy_items = 0
    unhealthy_items = 0
    
    for o in enriched_orders:
        for it in o["items"]:
            tags = it["categories"]
            total_items += it["quantity"]
            if "high_protein" in tags or "protein" in tags:
                protein_items += it["quantity"]
            if "healthy" in tags or "balanced" in tags:
                healthy_items += it["quantity"]
            if "fast_food" in tags or "junk_food" in tags or "dessert" in tags or "sugary_beverage" in tags:
                unhealthy_items += it["quantity"]
                
    protein_score_val = round((protein_items / total_items * 100.0), 1) if total_items > 0 else 0.0
    
    # Healthy vs Unhealthy Ratio
    total_health_unhealth = healthy_items + unhealthy_items
    healthy_meals_pct = round((healthy_items / total_health_unhealth * 100.0), 1) if total_health_unhealth > 0 else 50.0
    unhealthy_meals_pct = 100.0 - healthy_meals_pct
    
    # Late Night Ordering %
    late_night_pct = round((late_night_orders / len(orders) * 100.0), 1)
    
    # Weekday vs Weekend splits to calculate Binge Drop
    weekday_orders = []
    weekend_orders = []
    
    for o in enriched_orders:
        try:
            dt = datetime.strptime(o["order_date"], "%Y-%m-%d")
            is_weekend = dt.weekday() >= 4  # Fri, Sat, Sun
        except Exception:
            is_weekend = False
            
        if is_weekend:
            weekend_orders.append(o)
        else:
            weekday_orders.append(o)
            
    weekday_health = calculate_score(weekday_orders, rules) if weekday_orders else health_score_val
    weekend_health = calculate_score(weekend_orders, rules) if weekend_orders else health_score_val
    
    binge_drop = weekday_health - weekend_health
    weekend_binge_score_val = max(0.0, min(100.0, round(binge_drop * 2.5, 1))) if binge_drop > 0 else 0.0
    
    # 5. Top Aggregates
    top_restaurants = []
    for r_name in restaurant_orders.keys():
        top_restaurants.append({
            "name": r_name,
            "orders": restaurant_orders[r_name],
            "spend": round(restaurant_spend[r_name], 2)
        })
    top_restaurants.sort(key=lambda x: x["spend"], reverse=True)
    top_restaurants = top_restaurants[:5]
    
    top_dishes = []
    for d_name, cnt in dish_counts.items():
        tags = classifications.get(d_name, ["balanced"])
        # Format tags for UI representation
        formatted_categories = [t.replace("_", " ").title() for t in tags]
        top_dishes.append({
            "name": d_name,
            "count": cnt,
            "categories": formatted_categories
        })
    top_dishes.sort(key=lambda x: x["count"], reverse=True)
    top_dishes = top_dishes[:5]
    
    spending_trends = []
    for m_key in sorted(spending_by_month.keys()):
        spending_trends.append({
            "month": m_key,
            "spend": round(spending_by_month[m_key], 2),
            "orders": orders_by_month[m_key]
        })
        
    # Most Ordered Category (tag)
    most_ordered_cat = "Balanced"
    if category_counts:
        most_ordered_cat = max(category_counts, key=category_counts.get)
        
    # Weekly Insights (without calories)
    weekday_spend = sum(o["order_total"] for o in weekday_orders)
    weekend_spend = sum(o["order_total"] for o in weekend_orders)
    
    weekly_insights = {
        "weekday_spend": round(weekday_spend, 2),
        "weekday_orders": len(weekday_orders),
        "weekday_health_score": round(weekday_health),
        "weekend_spend": round(weekend_spend, 2),
        "weekend_orders": len(weekend_orders),
        "weekend_health_score": round(weekend_health),
        "binge_difference": round(binge_drop)
    }
    
    # 6. Explainability factors
    positive_factors = []
    negative_factors = []
    
    # Compute counts of healthy, fast food, junk food and dessert orders
    healthy_meals_count = sum(1 for o in enriched_orders if any("healthy" in it["categories"] for it in o["items"]))
    fast_food_meals_count = sum(1 for o in enriched_orders if any("fast_food" in it["categories"] for it in o["items"]))
    junk_food_meals_count = sum(1 for o in enriched_orders if any("junk_food" in it["categories"] for it in o["items"]))
    dessert_meals_count = sum(1 for o in enriched_orders if any("dessert" in it["categories"] or "sugary_beverage" in it["categories"] for it in o["items"]))
    
    healthy_meals_ratio_pct = round((healthy_meals_count / len(orders)) * 100)
    fast_food_ratio_pct = round((fast_food_meals_count / len(orders)) * 100)
    junk_food_ratio_pct = round((junk_food_meals_count / len(orders)) * 100)
    dessert_ratio_pct = round((dessert_meals_count / len(orders)) * 100)
    
    if healthy_meals_ratio_pct >= 25:
        positive_factors.append(f"Healthy meals represent {healthy_meals_ratio_pct}% of your orders")
    if dessert_ratio_pct < 12:
        positive_factors.append(f"Low dessert ordering frequency ({dessert_ratio_pct}% of orders)")
    if protein_score_val >= 50:
        positive_factors.append(f"Good protein inclusion with a Protein Score of {round(protein_score_val)}/100")
    if binge_drop <= 5:
        positive_factors.append("Consistent eating habits (no weekend drop detected)")
        
    if fast_food_ratio_pct >= 30:
        negative_factors.append(f"High fast food consumption ({fast_food_ratio_pct}% of orders)")
    if junk_food_ratio_pct >= 25:
        negative_factors.append(f"Junk food represents {junk_food_ratio_pct}% of ordered items")
    if binge_drop > 8:
        negative_factors.append(f"Weekend binge behavior detected (health score drops by {round(binge_drop)} points on weekends)")
    if late_night_pct >= 15:
        negative_factors.append(f"Frequent late-night ordering ({late_night_pct}% of orders placed after 10 PM)")
        
    if not positive_factors:
        positive_factors.append("Getting started! Keep ordering healthy dishes to build positive factors")
    if not negative_factors:
        negative_factors.append("No critical negative habits detected so far. Excellent!")
        
    health_score_breakdown = {
        "score": round(health_score_val),
        "positive_factors": positive_factors,
        "negative_factors": negative_factors
    }
    
    # Sort enriched orders descending by date for visual table
    enriched_orders.sort(key=lambda x: x["order_date"], reverse=True)
    
    # Format tags for items in orders list to match title case for UI
    for o in enriched_orders:
        for it in o["items"]:
            it["categories"] = [t.replace("_", " ").title() for t in it["categories"]]
            
    return {
        "total_spend": round(total_spend, 2),
        "total_orders": len(orders),
        "avg_order_value": round(total_spend / len(orders), 2),
        "health_score": round(health_score_val),
        "protein_score": round(protein_score_val),
        "healthy_unhealthy_ratio": {
            "healthy": round(healthy_meals_pct),
            "unhealthy": round(unhealthy_meals_pct)
        },
        "category_distribution": category_counts,
        "spending_trends": spending_trends,
        "weekly_insights": weekly_insights,
        "top_restaurants": top_restaurants,
        "top_dishes": top_dishes,
        "health_score_breakdown": health_score_breakdown,
        "late_night_percentage": late_night_pct,
        "weekend_binge_score": round(weekend_binge_score_val),
        "most_ordered_category": most_ordered_cat,
        "orders_list": enriched_orders
    }
