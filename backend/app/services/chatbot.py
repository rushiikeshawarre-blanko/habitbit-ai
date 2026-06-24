from pydantic import BaseModel
from typing import List, Dict, Any
from app.core.config import settings

class ChatMessage(BaseModel):
    role: str  # "user", "assistant", "system"
    content: str

def generate_mock_chatbot_response(message: str, profile: Dict[str, Any]) -> str:
    """Generate a highly contextual nutrition-free mock response when OpenAI key is missing."""
    msg = message.lower()
    
    health_score = profile.get("health_score", 0)
    protein_score = profile.get("protein_score", 0)
    healthy_unhealthy = profile.get("healthy_unhealthy_ratio", {})
    healthy_ratio = healthy_unhealthy.get("healthy", 50)
    
    total_spend = profile.get("total_spend", 0.0)
    weekly = profile.get("weekly_insights", {})
    binge_drop = weekly.get("binge_difference", 0)
    late_night = profile.get("late_night_percentage", 0.0)
    
    top_rests = [r["name"] for r in profile.get("top_restaurants", [])]
    rest_names = ", ".join(top_rests) if top_rests else "None"
    
    # Simple rule-based chatbot responses respecting the "no calories/macros" rule
    if "health" in msg or "score" in msg:
        return (
            "**1. Health Summary**\n"
            f"Your diet has a nutritionist-rated Health Score of **{health_score}/100** with a Protein Score of **{protein_score}/100**.\n\n"
            "**2. Key Concern**\n"
            f"Weekend ordering shows a drop of **{binge_drop} points** in your diet quality, suggesting binge eating.\n\n"
            "**3. Positive Habit**\n"
            f"Healthy meals make up **{healthy_ratio}%** of your overall orders, showing a good foundation.\n\n"
            "**4. Improvement Suggestions**\n"
            "Limit ordering fast food on weekends, and look for high-protein items like paneer or chicken starters."
            "\n\n*(Note: This is a fallback mock coach because the OpenAI API Key is not set in backend/.env)*"
        )
        
    if "protein" in msg:
        return (
            "**1. Health Summary**\n"
            f"Your Protein Score is **{protein_score}/100**. This tracks how often you choose protein-rich meals.\n\n"
            "**2. Key Concern**\n"
            "Many of your orders fall into general balanced carbs or fast food categories lacking clean protein.\n\n"
            "**3. Positive Habit**\n"
            f"You order from **{top_rests[0] if top_rests else 'your local restaurants'}** frequently, which offers several protein starters.\n\n"
            "**4. Improvement Suggestions**\n"
            "When ordering, look for grilled, roasted, or tandoori items (e.g. paneer tikka, grilled chicken) rather than fried curries or breads."
            "\n\n*(Note: This is a fallback mock coach because the OpenAI API Key is not set in backend/.env)*"
        )
        
    if "weekend" in msg or "binge" in msg or "late" in msg:
        return (
            "**1. Health Summary**\n"
            f"Your late-night ordering frequency stands at **{late_night}%** of all orders, and your weekend drop is **{binge_drop} points**.\n\n"
            "**2. Key Concern**\n"
            "Late night orders are highly correlated with fast food and junk food choices.\n\n"
            "**3. Positive Habit**\n"
            "Your weekday (Mon-Thu) diet shows a cleaner eating pattern.\n\n"
            "**4. Improvement Suggestions**\n"
            "Try putting a curfew on ordering apps after 10 PM, or stock healthy protein snacks at home to prevent late-night binging."
            "\n\n*(Note: This is a fallback mock coach because the OpenAI API Key is not set in backend/.env)*"
        )

    # General mock response format
    return (
        "**1. Health Summary**\n"
        f"I've analyzed your Swiggy and Zomato history. Your Health Score is **{health_score}/100** and Protein Score is **{protein_score}/100**.\n\n"
        "**2. Key Concern**\n"
        f"You have a **{late_night}%** late-night order rate, which drives down your overall score.\n\n"
        "**3. Positive Habit**\n"
        f"You select healthy items in **{healthy_ratio}%** of your meals, showcasing positive choices.\n\n"
        "**4. Improvement Suggestions**\n"
        f"Consider ordering from healthier menus on weekends and swapping sugary drinks for water or buttermilk."
        "\n\n*(Note: This is a fallback mock coach because the OpenAI API Key is not set in backend/.env)*"
    )

def ask_diet_assistant(messages: List[ChatMessage], profile: Dict[str, Any]) -> str:
    """Send chat messages with nutritionist rules context to OpenAI or return fallback."""
    if not settings.OPENAI_API_KEY:
        last_user_message = next((m.content for m in reversed(messages) if m.role == "user"), "")
        return generate_mock_chatbot_response(last_user_message, profile)
        
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        health_score = profile.get("health_score", 0)
        protein_score = profile.get("protein_score", 0)
        
        healthy_unhealthy = profile.get("healthy_unhealthy_ratio", {})
        healthy_ratio = healthy_unhealthy.get("healthy", 50)
        
        total_orders = profile.get("total_orders", 0)
        total_spend = profile.get("total_spend", 0.0)
        
        # Ratios
        breakdown = profile.get("health_score_breakdown", {})
        positive_factors = ", ".join(breakdown.get("positive_factors", []))
        negative_factors = ", ".join(breakdown.get("negative_factors", []))
        
        # Binge and Late night metrics
        weekly = profile.get("weekly_insights", {})
        binge_drop = weekly.get("binge_difference", 0)
        late_night = profile.get("late_night_percentage", 0.0)
        
        system_instruction = (
            "You are HabitBite AI Coach. You are not a doctor. You are not a nutritionist.\n"
            "Use ONLY the nutritionist-derived scores and analytics supplied below. "
            "NEVER estimate or make up: calories, protein grams, fat grams, carbohydrates, or medical conditions.\n\n"
            "Input Analytics Profile:\n"
            f"- Health Score: {health_score}/100\n"
            f"- Protein Score: {protein_score}/100\n"
            f"- Healthy Meals %: {healthy_ratio}%\n"
            f"- Total Orders: {total_orders}\n"
            f"- Monthly Spend: ₹{total_spend}\n"
            f"- Late Night Ordering %: {late_night}%\n"
            f"- Weekend Health Score Drop: {binge_drop} points\n"
            f"- Positive Factors Detected: {positive_factors}\n"
            f"- Negative Factors Detected: {negative_factors}\n\n"
            "Allowed language examples:\n"
            "  - 'Your health score is lower because 47% of your orders were categorized as fast food.'\n"
            "  - 'You frequently order late at night.'\n"
            "  - 'Protein-rich meals represent only 18% of your orders.'\n"
            "NOT Allowed language examples:\n"
            "  - 'You consumed 82 grams of protein.' (NEVER state gram weights!)\n"
            "  - 'You ate 2500 calories.' (NEVER mention calories!)\n"
            "  - 'You have a zinc deficiency.' (NEVER mention medical conditions!)\n\n"
            "Generate your response in EXACTLY 4 sections in Markdown format:\n"
            "**1. Health Summary**\n"
            "[Brief summary of the score]\n\n"
            "**2. Key Concern**\n"
            "[Identify the chief negative habit factor]\n\n"
            "**3. Positive Habit**\n"
            "[Highlight a positive habit factor]\n\n"
            "**4. Improvement Suggestions**\n"
            "[Provide 1-2 practical food swaps or lifestyle tips]\n\n"
            "Ensure the entire response is a MAXIMUM of 200 words. Be concise and direct."
        )
        
        # Prepare OpenAI chat input
        api_messages = [{"role": "system", "content": system_instruction}]
        for msg in messages:
            api_messages.append({"role": msg.role, "content": msg.content})
            
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=api_messages,
            temperature=0.4, # Lower temperature for strict adherence to formatting
            max_tokens=300
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        last_user_message = next((m.content for m in reversed(messages) if m.role == "user"), "")
        return generate_mock_chatbot_response(last_user_message, profile) + f"\n\n*(Error contacting AI: {str(e)})*"
