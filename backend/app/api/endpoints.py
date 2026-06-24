import os
import shutil
import tempfile
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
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
