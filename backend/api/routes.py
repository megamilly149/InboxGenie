from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from api.models import (
    ChatRequest,
    ChatResponse,
    SummarizeRequest,
    SummarizeResponse,
    CategorizeRequest,
    CategorizeResponse,
    DraftRequest,
    DraftResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    ModelOption,
    SettingsOptionsResponse,
    SuggestRequest,
    SuggestResponse,
    UserOption,
)
from api.dependencies import get_ai_service
from services.ai_service import AIService
from services.openrouter_service import get_openrouter_service
import logging
import json
import os
import tempfile
import shutil
from pathlib import Path

from rag.ingestion import EmailIngestionPipeline
from rag.retrieval import EmailRetrieval
from database.supabase_client import SupabaseVectorClient

# Clerk authentication
from core.auth import require_auth, require_admin_auth
from core.user_service import get_user_service
from core.rag_config import rag_config

logger = logging.getLogger(__name__)
router = APIRouter()


THRESHOLD_CHOICES: list[tuple[float, str]] = [
    (0.2, "0.20 – Broader results"),
    (0.25, "0.25 – Balanced recall"),
    (0.3, "0.30 – Default"),
    (0.35, "0.35 – Stricter matching"),
    (0.4, "0.40 – High confidence only"),
]

MAX_RESULT_CHOICES: list[tuple[int, str]] = [
    (5, "5 results"),
    (10, "10 results (default)"),
    (15, "15 results"),
    (20, "20 results"),
    (25, "25 results"),
]


def _build_model_options() -> list[ModelOption]:
    service = get_openrouter_service()
    available = service.get_available_models()
    default_code = service.get_default_model()
    options: list[ModelOption] = []

    for sort_order, (model_code, info) in enumerate(available.items()):
        option_id = model_code.replace("/", "-")
        options.append(
            ModelOption(
                id=option_id,
                model_code=model_code,
                display_name=info.get("name", model_code),
                provider=info.get("provider"),
                is_default=model_code == default_code,
                is_active=True,
                sort_order=sort_order,
            )
        )
    return options


def _build_threshold_options() -> list[UserOption]:
    options: list[UserOption] = []
    default_threshold = rag_config.similarity_threshold

    for sort_order, (value, label) in enumerate(THRESHOLD_CHOICES):
        option_id = f"threshold-{int(value * 100)}"
        options.append(
            UserOption(
                id=option_id,
                option_type="threshold",
                value=float(value),
                label=label,
                is_default=abs(value - default_threshold) < 1e-9,
                sort_order=sort_order,
            )
        )

    # Ensure the configured default is represented even if it is custom
    if not any(option.is_default for option in options):
        options.append(
            UserOption(
                id="threshold-custom",
                option_type="threshold",
                value=float(default_threshold),
                label=f"{default_threshold:.2f} – Configured default",
                is_default=True,
                sort_order=len(options),
            )
        )

    return options


def _build_max_results_options() -> list[UserOption]:
    options: list[UserOption] = []
    default_max = rag_config.max_results

    for sort_order, (value, label) in enumerate(MAX_RESULT_CHOICES):
        option_id = f"max-results-{value}"
        options.append(
            UserOption(
                id=option_id,
                option_type="max_results",
                value=float(value),
                label=label,
                is_default=value == default_max,
                sort_order=sort_order,
            )
        )

    if not any(option.is_default for option in options):
        options.append(
            UserOption(
                id="max-results-custom",
                option_type="max_results",
                value=float(default_max),
                label=f"{default_max} results – Configured default",
                is_default=True,
                sort_order=len(options),
            )
        )

    return options

@router.post("/chat", response_model=ChatResponse, summary="General chat with message history")
async def chat(
    request: ChatRequest, 
    ai_service: AIService = Depends(get_ai_service)
):
    """
    General purpose chat endpoint for conversational interactions.
    Accepts ordered message history compatible with Vercel AI SDK formats.
    """
    try:
        # Convert request messages to llama_index ChatMessage
        from llama_index.core.llms import ChatMessage as LIMessage
        history = [LIMessage(role=m.role, content=m.content) for m in request.messages]
        from prompts.chat import build_chat_messages_from_history
        li_messages = build_chat_messages_from_history(history)
        reply = await ai_service.chat(li_messages)
        return ChatResponse(reply=reply)
    except Exception as e:
        logger.exception(f"Chat endpoint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate chat response"
        )

@router.post("/summarize", response_model=SummarizeResponse, summary="Summarize text")
async def summarize(
    request: SummarizeRequest, 
    ai_service: AIService = Depends(get_ai_service)
):
    """
    Summarize email or document content.
    """
    try:
        summary = await ai_service.summarize(text=request.text)
        return SummarizeResponse(summary=summary)
    except Exception as e:
        logger.exception(f"Summarize endpoint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate summary"
        )

@router.post("/categorize", response_model=CategorizeResponse, summary="Categorize email")
async def categorize(
    request: CategorizeRequest,
    model: str | None = None,
    prompt_id: str | None = None,
    ai_service: AIService = Depends(get_ai_service)
):
    """
    Categorize email content into predefined categories.

    - **text**: Email content to categorize
    - **model**: (Optional) OpenRouter model code to use
    - **prompt_id**: (Optional) Custom prompt template UUID

    Returns category and confidence score.
    """
    try:
        # For now, use default AIService
        # TODO: Enhance AIService to accept custom model and prompt
        category, confidence = await ai_service.categorize(request.text)

        # Log if custom config was requested (for future implementation tracking)
        if model or prompt_id:
            logger.info(
                f"Custom config requested but not yet supported: "
                f"model={model}, prompt_id={prompt_id}"
            )

        return CategorizeResponse(category=category, confidence=confidence)
    except Exception as e:
        logger.exception(f"Categorize endpoint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to categorize email"
        )

@router.post("/draft", response_model=DraftResponse, summary="Draft email")
async def draft_email(
    request: DraftRequest, 
    ai_service: AIService = Depends(get_ai_service)
):
    """
    Draft an email based on provided prompt and tone.
    """
    try:
        draft = await ai_service.draft_email(prompt=request.prompt, tone=request.tone)
        return DraftResponse(draft=draft)
    except Exception as e:
        logger.exception(f"Draft endpoint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate email draft"
        )

@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health_check(ai_service: AIService = Depends(get_ai_service)):
    """
    Health check endpoint with provider status information.
    """
    try:
        status_info = ai_service.get_service_status()
        return HealthResponse(status="healthy", providers=status_info)
    except Exception as e:
        logger.exception(f"Health check error: {e}")
        return HealthResponse(status="unhealthy")


@router.get(
    "/settings/options",
    response_model=SettingsOptionsResponse,
    summary="Get model and retrieval configuration options",
)
async def get_settings_options(_: dict = Depends(require_auth)) -> SettingsOptionsResponse:
    """
    Provide dropdown options for model selection and RAG retrieval tuning.
    Requires authentication because it reflects project configuration.
    """
    return SettingsOptionsResponse(
        models=_build_model_options(),
        thresholds=_build_threshold_options(),
        max_results=_build_max_results_options(),
    )


# RAG Endpoints
@router.post("/ingest/json", response_model=IngestResponse, summary="Ingest JSON email data")
async def ingest_json(request: IngestRequest):
    """Ingest JSON email data into the RAG pipeline."""
    try:
        pipeline = EmailIngestionPipeline()

        # Save JSON to temporary file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(request.json_data, f)
            temp_path = f.name

        # Process JSON file
        chunks = pipeline.process_json_file(temp_path)

        # Store in database
        db_client = SupabaseVectorClient()
        success = db_client.insert_documents(chunks)

        # Clean up temp file
        os.unlink(temp_path)

        return IngestResponse(
            success=success,
            message=(
                f"Successfully processed {len(chunks)} chunks"
                if success
                else "Failed to store documents"
            ),
            chunks_processed=len(chunks),
        )
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Ingestion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest data: {str(e)}",
        )


@router.post("/ingest/file", response_model=IngestResponse, summary="Ingest file")
async def ingest_file(file: UploadFile = File(...), email: str | None = Form(default=None)):
    """Ingest a file (PDF, DOCX, TXT, MD) into the RAG pipeline."""
    try:
        allowed_extensions = [".pdf", ".docx", ".txt", ".md", ".json"]
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type {file_ext} not supported. Allowed: {allowed_extensions}",
            )

        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            shutil.copyfileobj(file.file, tmp_file)
            temp_path = tmp_file.name

        pipeline = EmailIngestionPipeline()

        # Process based on file type
        if file_ext == ".json":
            chunks = pipeline.process_json_file(temp_path)
        else:
            if email is None:
                email = rag_config.default_email
            chunks = pipeline.process_file(temp_path, email)

        # Store in database
        db_client = SupabaseVectorClient()
        success = db_client.insert_documents(chunks)

        # Clean up temp file
        os.unlink(temp_path)

        return IngestResponse(
            success=success,
            message=(
                f"Successfully processed {file.filename}" if success else "Failed to store documents"
            ),
            chunks_processed=len(chunks),
        )
    except Exception as e:  # noqa: BLE001
        logger.exception(f"File ingestion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest file: {str(e)}",
        )


@router.post("/suggest", response_model=SuggestResponse, summary="Query email knowledge base")
async def suggest(
    request: SuggestRequest,
    model: str | None = None,
    prompt_id: str | None = None,
    threshold: float | None = None,
    max_results: int | None = None,
):
    """
    Query the email knowledge base using RAG.

    Optional configuration parameters allow customization of the RAG pipeline:
    - model: OpenRouter model code (e.g., 'openai/gpt-oss-120b')
    - prompt_id: Prompt template UUID to use
    - threshold: Similarity threshold (0.0-1.0)
    - max_results: Maximum number of results to return

    If not provided, defaults will be used.
    """
    try:
        # Get config values or use defaults
        # For now, use defaults since EmailRetrieval doesn't support custom configs yet
        # TODO: Enhance EmailRetrieval to accept model and prompt parameters
        retrieval = EmailRetrieval()
        result = retrieval.query(question=request.question, email=request.email)

        # Log if custom config was requested (for future implementation tracking)
        if any([model, prompt_id, threshold, max_results]):
            logger.info(
                f"Custom config requested but not yet supported: "
                f"model={model}, prompt_id={prompt_id}, threshold={threshold}, max_results={max_results}"
            )

        return SuggestResponse(
            answer=result["answer"],
            chunks=result["chunks"],
            similarity_scores=result["similarity_scores"],
        )
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Suggest endpoint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process query",
        )


# Authentication Test Endpoints
@router.get("/auth/debug", summary="Debug JWT token contents")
async def debug_auth(user: dict = Depends(require_auth)):
    """
    Debug endpoint to see what's in the JWT token.
    """
    return {
        "message": "JWT token decoded successfully",
        "token_contents": user["session_claims"],
        "extracted_user_data": {
            "user_id": user["user_id"],
            "email": user["email"],
            "email_verified": user["email_verified"],
        }
    }


@router.get("/auth/test", summary="Test authentication")
async def test_auth(user: dict = Depends(require_auth)):
    """
    Test endpoint to verify Clerk authentication is working.
    Requires valid Clerk JWT token.
    """
    user_service = get_user_service()

    # Get or create user record
    db_user = user_service.get_or_create_user(
        clerk_id=user["user_id"],
        email=user["email"]
    )

    return {
        "message": "Authentication successful",
        "user": {
            "clerk_id": user["user_id"],
            "email": user["email"],
            "role": db_user["role"],
            "email_verified": user["email_verified"],
        }
    }


@router.get("/auth/admin-test", summary="Test admin authentication")
async def test_admin_auth(admin_user: dict = Depends(require_admin_auth)):
    """
    Test endpoint to verify admin authentication is working.
    Requires valid Clerk JWT token from an admin user.
    """
    return {
        "message": "Admin authentication successful",
        "admin": {
            "clerk_id": admin_user["user_id"],
            "email": admin_user["email"],
            "is_admin": admin_user["is_admin"],
        }
    }
