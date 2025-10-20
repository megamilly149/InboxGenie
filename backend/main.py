import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from api.routes import router
from api.evals_routes import router as evals_router
from core.config import Settings

# Load environment variables from .env file
load_dotenv()

# Initialize settings and logging
settings = Settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    """Application lifespan context manager."""
    # Startup
    logger.info("Starting InboxGenie API")
    logger.info("Log level: %s", settings.log_level)
    logger.info("LLM Provider: OpenRouter")
    logger.info("Default Model: openai/gpt-oss-120b")

    # Verify OpenRouter is configured
    try:
        from services.openrouter_service import get_openrouter_service
        openrouter = get_openrouter_service()
        logger.info("OpenRouter service initialized with %d models", len(openrouter.AVAILABLE_MODELS))
    except Exception as e:
        logger.error("Failed to initialize OpenRouter service: %s", e)

    yield
    # Shutdown
    logger.info("Shutting down InboxGenie API")

# Create FastAPI app
app = FastAPI(
    title="InboxGenie API",
    description="AI-powered email assistance API with chat, summarization, categorization, and drafting capabilities",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(router, tags=["AI Operations"])
app.include_router(evals_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
