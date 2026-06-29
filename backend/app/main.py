from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.endpoints import router as api_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-powered food habit analytics from Zomato & Swiggy order history",
    version="1.0.0"
)

# Set up CORS middleware for Next.js frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://habitbite.vercel.app",
        "https://habitbite.in",
        "https://www.habitbite.in",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "status": "online",
        "project": settings.PROJECT_NAME,
        "openai_configured": bool(settings.OPENAI_API_KEY)
    }

# Include API endpoints
app.include_router(api_router, prefix="/api")
