"""RAG Pipeline Configuration."""

import os
from pydantic import BaseModel, Field


class RAGConfig(BaseModel):
    """Configuration for RAG pipeline."""

    # Chunking Configuration
    chunk_size: int = Field(default=1024, description="Size of text chunks")
    chunk_overlap: int = Field(default=128, description="Overlap between chunks")

    # Embedding Configuration
    embedding_model: str = Field(
        default="text-embedding-3-small",
        description="OpenAI embedding model",
    )
    embedding_dimension: int = Field(
        default=1536, description="Embedding vector dimension"
    )
    embedding_batch_size: int = Field(
        default=128, description="Number of texts to embed per batch"
    )

    # Retrieval Configuration
    similarity_threshold: float = Field(
        default=0.3, description="Minimum similarity score for retrieval"
    )
    max_results: int = Field(
        default=10, description="Maximum number of results to return"
    )

    # Default Values
    default_email: str = Field(
        default="meaganprice@student.fullsail.edu",
        description="Default email for file uploads",
    )

    # Metadata Extraction
    title_extractor_nodes: int = Field(
        default=5, description="Number of nodes for title extraction"
    )
    qa_extractor_questions: int = Field(
        default=3, description="Number of questions to extract"
    )

    # Performance
    enable_parallel_extraction: bool = Field(
        default=True, description="Use multiple LLMs for faster metadata extraction"
    )
    extraction_batch_size: int = Field(
        default=5, description="Batch size for parallel extraction"
    )
    enable_metadata_extraction: bool = Field(
        default=True, description="Enable Title/QA metadata extraction"
    )


# Global configuration instance
rag_config = RAGConfig()


def _get_env(name: str) -> str | None:
    val = os.getenv(name)
    return val if val not in (None, "") else None


def _parse_bool(val: str | None, default: bool) -> bool:
    if val is None:
        return default
    return val.lower() in {"1", "true", "yes", "y", "on"}


def _maybe_int(val: str | None, default: int) -> int:
    try:
        return int(val) if val is not None else default
    except Exception:
        return default


def _maybe_float(val: str | None, default: float) -> float:
    try:
        return float(val) if val is not None else default
    except Exception:
        return default


# Environment overrides for performance tuning
FAST = _parse_bool(_get_env("RAG_FAST"), False)
if FAST:
    rag_config.enable_metadata_extraction = False

rag_config.chunk_size = _maybe_int(_get_env("RAG_CHUNK_SIZE"), rag_config.chunk_size)
rag_config.chunk_overlap = _maybe_int(_get_env("RAG_CHUNK_OVERLAP"), rag_config.chunk_overlap)
rag_config.embedding_batch_size = _maybe_int(_get_env("RAG_EMBED_BATCH_SIZE"), rag_config.embedding_batch_size)
rag_config.similarity_threshold = _maybe_float(_get_env("RAG_SIMILARITY_THRESHOLD"), rag_config.similarity_threshold)
rag_config.max_results = _maybe_int(_get_env("RAG_MAX_RESULTS"), rag_config.max_results)
rag_config.default_email = _get_env("RAG_DEFAULT_EMAIL") or rag_config.default_email



