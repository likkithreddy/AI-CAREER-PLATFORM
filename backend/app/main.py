from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import interview, resume, auth
from app.core.database import connect_db, close_db
import logging
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="AI Career Platform",
    description="Unified Platform for AI Interviews and Resume Analysis",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(interview.router)
app.include_router(resume.router)


@app.on_event("startup")
async def startup_event():
    """Initialize database and check API keys on startup"""
    # Connect to database
    await connect_db()
    
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
    
    startup_messages = []
    
    if not gemini_api_key:
        startup_messages.append("⚠️  GEMINI_API_KEY not configured. Answer evaluation will use fallback scoring.")
    else:
        startup_messages.append("✓ Gemini API key configured for answer evaluation.")
    
    if not openrouter_api_key:
        startup_messages.append("⚠️  OPENROUTER_API_KEY not configured. Question generation will use fallback phrasing.")
    else:
        startup_messages.append("✓ OpenRouter API key configured for question generation.")
    
    if not gemini_api_key and not openrouter_api_key:
        logger.warning("⚠️  WARNING: No API keys configured. The app will run but use only fallback responses.")
    
    for msg in startup_messages:
        if "⚠️" in msg:
            logger.warning(msg)
        else:
            logger.info(msg)


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown"""
    await close_db()


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    gemini_status = "configured" if os.getenv("GEMINI_API_KEY") else "not configured"
    return {
        "status": "ok",
        "message": "AI Career Platform is running",
        "version": "1.0.0",
        "gemini": gemini_status
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
