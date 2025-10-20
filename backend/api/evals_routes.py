from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, StreamingResponse

from api.dependencies import get_categorization_eval_service
from api.models import (
    CategorizationEvalAnswerRequest,
    CategorizationEvalQuestionsResponse,
    CategorizationEvalStatsResponse,
    CategorizationEvalSampleModel,
    CategorizationModelStats,
    CategorizationPendingSample,
    EmailCategory,
    SimpleStatusResponse,
)
from core.auth import require_auth, require_admin_auth
from core.user_service import get_user_service


router = APIRouter(prefix="/evals", tags=["Evaluations"])


@router.get("/categorization/questions", response_model=CategorizationEvalQuestionsResponse)
async def get_categorization_questions(
    limit: int = Query(20, ge=1, le=100),
    auth_user: dict = Depends(require_auth),
):
    user_service = get_user_service()
    user_record = user_service.get_or_create_user(
        clerk_id=auth_user.get("user_id"),
        email=auth_user.get("email"),
    )

    eval_service = get_categorization_eval_service()
    rows = eval_service.get_unanswered_samples(user_record["id"], limit)

    samples = [
        CategorizationEvalSampleModel(
            sample_id=row["id"],
            external_id=row["external_id"],
            email_subject=row.get("email_subject"),
            email_text=row["email_text"],
            prompt_version=row["prompt_version"],
        )
        for row in rows
    ]

    return CategorizationEvalQuestionsResponse(
        samples=samples,
        categories=list(EmailCategory),
    )


@router.post("/categorization/answer", response_model=SimpleStatusResponse)
async def submit_categorization_answer(
    payload: CategorizationEvalAnswerRequest,
    auth_user: dict = Depends(require_auth),
):
    user_service = get_user_service()
    user_record = user_service.get_or_create_user(
        clerk_id=auth_user.get("user_id"),
        email=auth_user.get("email"),
    )

    eval_service = get_categorization_eval_service()
    eval_service.save_categorization_response(
        sample_id=payload.sample_id,
        user_id=user_record["id"],
        category=payload.category.value,
    )
    return SimpleStatusResponse(ok=True)


@router.get("/categorization/stats", response_model=CategorizationEvalStatsResponse)
async def get_categorization_stats(
    min_votes: int = Query(1, ge=1, le=10),
    _: dict = Depends(require_admin_auth),
):
    eval_service = get_categorization_eval_service()
    stats = eval_service.get_categorization_stats(min_votes=min_votes)

    models = [CategorizationModelStats(**model) for model in stats["models"]]
    pending = [CategorizationPendingSample(**row) for row in stats["pending_samples"]]
    needs_review = [CategorizationPendingSample(**row) for row in stats["needs_review_samples"]]

    return CategorizationEvalStatsResponse(
        min_votes=stats["min_votes"],
        total_samples=stats["total_samples"],
        models=models,
        pending_samples=pending,
        needs_review_samples=needs_review,
    )


@router.get("/categorization/export")
async def export_categorization_data(
    format: str = Query("jsonl", pattern="^(json|jsonl|csv)$"),
    _: dict = Depends(require_admin_auth),
):
    eval_service = get_categorization_eval_service()

    if format == "json":
        dataset = eval_service.load_full_dataset()
        return JSONResponse(dataset)

    if format == "csv":
        iterator = eval_service.iter_export_csv()
        return StreamingResponse(iterator, media_type="text/csv")

    iterator = eval_service.iter_export_jsonl()
    return StreamingResponse(iterator, media_type="application/jsonl")
