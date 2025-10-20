from pydantic import BaseModel, Field, field_validator, ConfigDict
from enum import Enum
from typing import Optional, List, Literal
from uuid import UUID

class EmailCategory(str, Enum):
    """Email category enumeration."""
    primary = "primary"
    social = "social"
    promotions = "promotions"
    updates = "updates"
    forums = "forums"
    spam = "spam"

class ChatMessageModel(BaseModel):
    """Single chat message in a conversation thread."""
    role: Literal["system", "user", "assistant"] = Field(..., description="Message role")
    content: str = Field(..., min_length=1, max_length=4000, description="Message content")

class ChatRequest(BaseModel):
    """Chat request model with message history."""
    messages: List[ChatMessageModel] = Field(
        ..., min_length=1, max_length=100, description="Ordered chat history"
    )

class SummarizeRequest(BaseModel):
    """Summarization request model."""
    text: str = Field(
        ...,
        min_length=20,
        max_length=20000,
        description="Text to summarize",
        json_schema_extra={
            "example": (
                "Hi team, following up on our quarterly review. Please prepare your slides by Friday, "
                "and include budget updates, key wins, risks, and next steps."
            )
        },
    )
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "text": "Hi team, following up on our quarterly review. Please prepare your slides by Friday, and include budget updates, key wins, risks, and next steps."
            }
        }
    )

class CategorizeRequest(BaseModel):
    """Categorization request model."""
    text: str = Field(..., min_length=5, max_length=20000, description="Email text to categorize")

class DraftRequest(BaseModel):
    """Email drafting request model."""
    prompt: str = Field(..., min_length=5, max_length=2000, description="Drafting instructions")
    tone: str = Field("professional", max_length=40, description="Email tone")

    @field_validator('tone')
    @classmethod
    def validate_tone(cls, v):
        allowed_tones = ['professional', 'casual', 'formal', 'friendly', 'direct']
        if v not in allowed_tones:
            raise ValueError(f'Tone must be one of: {", ".join(allowed_tones)}')
        return v

# Response Models
class ChatResponse(BaseModel):
    """Chat response model."""
    reply: str = Field(..., description="AI assistant response")

class SummarizeResponse(BaseModel):
    """Summarization response model."""
    summary: str = Field(..., description="Text summary")

class CategorizeResponse(BaseModel):
    """Categorization response model."""
    category: EmailCategory = Field(..., description="Predicted email category")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Prediction confidence")

class DraftResponse(BaseModel):
    """Email drafting response model."""
    draft: str = Field(..., description="Generated email draft")

class HealthResponse(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Service status")
    providers: Optional[dict] = Field(None, description="LLM provider status")


# RAG request/response models
class IngestRequest(BaseModel):
    """Ingestion request for JSON data."""
    email: str = Field(..., description="Email address to associate with the data")
    json_data: Optional[dict] = Field(
        None, description="JSON data to ingest"
    )
    file_path: Optional[str] = Field(None, description="Path to file to ingest")


class IngestResponse(BaseModel):
    """Ingestion response."""
    success: bool
    message: str
    chunks_processed: int


class SuggestRequest(BaseModel):
    """RAG query request."""
    question: str = Field(
        ..., min_length=1, max_length=1000, description="Question to ask"
    )
    email: str = Field(..., description="Email address to query documents for")


class SuggestResponse(BaseModel):
    """RAG query response."""
    answer: str
    chunks: List[dict]
    similarity_scores: List[float]


# Settings option models
class ModelOption(BaseModel):
    """Model option exposed to the UI."""
    id: str
    model_code: str
    display_name: str
    provider: Optional[str] = None
    is_default: bool = False
    is_active: bool = True
    sort_order: Optional[int] = None


class UserOption(BaseModel):
    """User option exposed to the UI (thresholds or max results)."""
    id: str
    option_type: str
    value: float
    label: str
    is_default: bool = False
    sort_order: Optional[int] = None
class SettingsOptionsResponse(BaseModel):
    """Response model for settings options."""
    models: List[ModelOption]
    thresholds: List[UserOption]
    max_results: List[UserOption]


# Evaluation models

class CategorizationEvalSampleModel(BaseModel):
    sample_id: UUID = Field(..., description="Identifier for the evaluation sample")
    external_id: str = Field(..., description="Deterministic external identifier")
    email_subject: Optional[str] = Field(None, description="Optional email subject")
    email_text: str = Field(..., description="Full email content")
    prompt_version: str = Field(..., description="Prompt template identifier")


class CategorizationEvalQuestionsResponse(BaseModel):
    samples: List[CategorizationEvalSampleModel]
    categories: List[EmailCategory]


class CategorizationEvalAnswerRequest(BaseModel):
    sample_id: UUID
    category: EmailCategory


class SimpleStatusResponse(BaseModel):
    ok: bool = True


class CategorizationModelStats(BaseModel):
    model_name: str
    accuracy: Optional[float]
    correct: int
    incorrect: int
    needs_review: int
    pending: int
    total_evaluable: int


class CategorizationPendingSample(BaseModel):
    sample_id: str
    external_id: str
    total_votes: int
    email_subject: Optional[str] = None
    email_preview: Optional[str] = None


class CategorizationEvalStatsResponse(BaseModel):
    min_votes: int
    total_samples: int
    models: List[CategorizationModelStats]
    pending_samples: List[CategorizationPendingSample]
    needs_review_samples: List[CategorizationPendingSample]
