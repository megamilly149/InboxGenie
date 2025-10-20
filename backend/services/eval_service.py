"""Services that power evaluation workflows."""

from __future__ import annotations

import csv
import json
import os
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json
from io import StringIO

from api.models import EmailCategory


def _normalize_category(value: str) -> str:
    """Validate that the category matches our enum values."""

    try:
        return EmailCategory(value.lower()).value
    except ValueError:  # noqa: PERF203
        raise ValueError(f"Invalid email category: {value}") from None


@dataclass(slots=True)
class CategorizationSample:
    id: UUID
    external_id: str
    email_subject: str | None
    email_text: str
    prompt_version: str
    reference_model_name: str | None
    reference_category: str | None
    reference_confidence: float | None
    total_votes: int
    majority_category: str | None
    majority_votes: int
    runner_up_votes: int
    needs_review: bool


class CategorizationEvalService:
    """Encapsulates database access for categorization evaluations."""

    def __init__(self) -> None:
        database_url = os.getenv("DIRECT_URL") or os.getenv("DATABASE_URL")
        if not database_url:
            raise ValueError("Database URL not configured for eval service")
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        self.database_url = database_url

    def _connect(self) -> psycopg.Connection[Any]:
        return psycopg.connect(self.database_url, row_factory=dict_row)

    def get_unanswered_samples(self, user_id: UUID, limit: int) -> list[dict[str, Any]]:
        query = """
            SELECT s.id, s.external_id, s.email_subject, s.email_text, s.prompt_version
            FROM categorization_eval_samples s
            LEFT JOIN categorization_eval_responses r
                ON r.sample_id = s.id AND r.user_id = %(user_id)s
            WHERE r.id IS NULL
            ORDER BY RANDOM()
            LIMIT %(limit)s;
        """

        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(query, {"user_id": user_id, "limit": limit})
            rows = cur.fetchall()
        return [dict(row) for row in rows]

    def save_categorization_response(self, sample_id: UUID, user_id: UUID, category: str) -> None:
        normalized = _normalize_category(category)
        statement = """
            INSERT INTO categorization_eval_responses (sample_id, user_id, human_category)
            VALUES (%(sample_id)s, %(user_id)s, %(category)s)
            ON CONFLICT (sample_id, user_id)
            DO UPDATE SET human_category = EXCLUDED.human_category, updated_at = NOW();
        """

        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                statement,
                {"sample_id": sample_id, "user_id": user_id, "category": normalized},
            )
            conn.commit()

    def upsert_sample(
        self,
        *,
        external_id: str,
        email_subject: str | None,
        email_text: str,
        prompt_version: str,
        reference_model_name: str | None = None,
        reference_category: str | None = None,
        reference_confidence: float | None = None,
    ) -> UUID:
        normalized_category = (
            _normalize_category(reference_category)
            if reference_category is not None
            else None
        )

        statement = """
            INSERT INTO categorization_eval_samples (
                external_id,
                email_subject,
                email_text,
                prompt_version,
                reference_model_name,
                reference_category,
                reference_confidence
            ) VALUES (
                %(external_id)s,
                %(email_subject)s,
                %(email_text)s,
                %(prompt_version)s,
                %(reference_model_name)s,
                %(reference_category)s,
                %(reference_confidence)s
            )
            ON CONFLICT (external_id)
            DO UPDATE SET
                email_subject = EXCLUDED.email_subject,
                email_text = EXCLUDED.email_text,
                prompt_version = EXCLUDED.prompt_version,
                reference_model_name = EXCLUDED.reference_model_name,
                reference_category = EXCLUDED.reference_category,
                reference_confidence = EXCLUDED.reference_confidence,
                updated_at = NOW()
            RETURNING id;
        """

        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                statement,
                {
                    "external_id": external_id,
                    "email_subject": email_subject,
                    "email_text": email_text,
                    "prompt_version": prompt_version,
                    "reference_model_name": reference_model_name,
                    "reference_category": normalized_category,
                    "reference_confidence": reference_confidence,
                },
            )
            sample_id = cur.fetchone()["id"]
            conn.commit()
        return sample_id

    def upsert_model_prediction(
        self,
        *,
        sample_id: UUID,
        model_name: str,
        predicted_category: str,
        confidence: float | None,
        latency_ms: int | None,
        model_response: dict[str, Any],
    ) -> None:
        normalized_category = _normalize_category(predicted_category)

        statement = """
            INSERT INTO categorization_eval_model_predictions (
                sample_id,
                model_name,
                predicted_category,
                confidence,
                latency_ms,
                model_response
            ) VALUES (
                %(sample_id)s,
                %(model_name)s,
                %(predicted_category)s,
                %(confidence)s,
                %(latency_ms)s,
                %(model_response)s
            )
            ON CONFLICT (sample_id, model_name)
            DO UPDATE SET
                predicted_category = EXCLUDED.predicted_category,
                confidence = EXCLUDED.confidence,
                latency_ms = EXCLUDED.latency_ms,
                model_response = EXCLUDED.model_response,
                updated_at = NOW();
        """

        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                statement,
                {
                    "sample_id": sample_id,
                    "model_name": model_name,
                    "predicted_category": normalized_category,
                    "confidence": confidence,
                    "latency_ms": latency_ms,
                    "model_response": Json(model_response),
                },
            )
            conn.commit()

    def _fetch_samples_with_consensus(self) -> list[CategorizationSample]:
        query = """
            SELECT
                s.id,
                s.external_id,
                s.email_subject,
                s.email_text,
                s.prompt_version,
                s.reference_model_name,
                s.reference_category,
                s.reference_confidence,
                COALESCE(c.total_votes, 0) AS total_votes,
                c.majority_category,
                COALESCE(c.majority_votes, 0) AS majority_votes,
                COALESCE(c.runner_up_votes, 0) AS runner_up_votes,
                COALESCE(c.needs_review, TRUE) AS needs_review
            FROM categorization_eval_samples s
            LEFT JOIN categorization_eval_consensus c ON c.sample_id = s.id;
        """

        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()

        return [CategorizationSample(**row) for row in rows]

    def _fetch_predictions(self) -> list[dict[str, Any]]:
        query = """
            SELECT sample_id, model_name, predicted_category, confidence
            FROM categorization_eval_model_predictions;
        """
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(query)
            return cur.fetchall()

    def _fetch_responses(self) -> list[dict[str, Any]]:
        query = """
            SELECT sample_id, user_id, human_category, submitted_at, updated_at
            FROM categorization_eval_responses;
        """
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(query)
            return cur.fetchall()

    def get_categorization_stats(self, min_votes: int = 1) -> dict[str, Any]:
        samples = self._fetch_samples_with_consensus()
        predictions = self._fetch_predictions()

        sample_lookup = {sample.id: sample for sample in samples}
        model_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "model_name": "",
                "correct": 0,
                "incorrect": 0,
                "needs_review": 0,
                "pending": 0,
            }
        )

        for prediction in predictions:
            sample_id = prediction["sample_id"]
            model_name = prediction["model_name"]
            predicted_category = _normalize_category(prediction["predicted_category"])
            stats = model_stats[model_name]
            stats["model_name"] = model_name

            sample = sample_lookup.get(sample_id)
            if sample is None:
                continue

            has_enough_votes = sample.total_votes >= min_votes
            has_clear_majority = sample.runner_up_votes < sample.majority_votes if sample.majority_category else False

            if not has_enough_votes:
                stats["pending"] += 1
                continue

            if not has_clear_majority or sample.majority_category is None:
                stats["needs_review"] += 1
                continue

            if predicted_category == sample.majority_category:
                stats["correct"] += 1
            else:
                stats["incorrect"] += 1

        for stats in model_stats.values():
            evaluable = stats["correct"] + stats["incorrect"]
            stats["total_evaluable"] = evaluable
            stats["accuracy"] = round(stats["correct"] / evaluable, 4) if evaluable else None

        pending_samples = [
            {
                "sample_id": str(sample.id),
                "external_id": sample.external_id,
                "total_votes": sample.total_votes,
                "email_subject": sample.email_subject,
                "email_preview": (sample.email_text[:160].strip() if sample.email_text else None),
            }
            for sample in samples
            if sample.total_votes < min_votes
        ]

        review_samples = [
            {
                "sample_id": str(sample.id),
                "external_id": sample.external_id,
                "total_votes": sample.total_votes,
                "email_subject": sample.email_subject,
                "email_preview": (sample.email_text[:160].strip() if sample.email_text else None),
            }
            for sample in samples
            if sample.total_votes >= min_votes and (
                sample.majority_category is None or sample.runner_up_votes == sample.majority_votes
            )
        ]

        return {
            "min_votes": min_votes,
            "total_samples": len(samples),
            "models": sorted(model_stats.values(), key=lambda item: item["model_name"]),
            "pending_samples": pending_samples,
            "needs_review_samples": review_samples,
        }

    def load_full_dataset(self) -> list[dict[str, Any]]:
        samples = self._fetch_samples_with_consensus()
        predictions = self._fetch_predictions()
        responses = self._fetch_responses()

        by_sample_predictions: dict[UUID, list[dict[str, Any]]] = defaultdict(list)
        for row in predictions:
            by_sample_predictions[row["sample_id"]].append(
                {
                    "model_name": row["model_name"],
                    "predicted_category": _normalize_category(row["predicted_category"]),
                    "confidence": row["confidence"],
                }
            )

        by_sample_responses: dict[UUID, list[dict[str, Any]]] = defaultdict(list)
        for row in responses:
            by_sample_responses[row["sample_id"]].append(
                {
                    "user_id": str(row["user_id"]),
                    "human_category": _normalize_category(row["human_category"]),
                    "submitted_at": row["submitted_at"].isoformat() if row["submitted_at"] else None,
                    "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
                }
            )

        dataset: list[dict[str, Any]] = []
        for sample in samples:
            dataset.append(
                {
                    "sample_id": str(sample.id),
                    "external_id": sample.external_id,
                    "email_subject": sample.email_subject,
                    "email_text": sample.email_text,
                    "prompt_version": sample.prompt_version,
                    "reference_model_name": sample.reference_model_name,
                    "reference_category": sample.reference_category,
                    "reference_confidence": sample.reference_confidence,
                    "total_votes": sample.total_votes,
                    "majority_category": sample.majority_category,
                    "majority_votes": sample.majority_votes,
                    "runner_up_votes": sample.runner_up_votes,
                    "needs_review": sample.needs_review,
                    "model_predictions": by_sample_predictions.get(sample.id, []),
                    "human_responses": by_sample_responses.get(sample.id, []),
                }
            )
        return dataset

    def iter_export_jsonl(self) -> Iterable[str]:
        for row in self.load_full_dataset():
            yield json.dumps(row)

    def iter_export_csv(self) -> Iterable[str]:
        dataset = self.load_full_dataset()
        header = [
            "sample_id",
            "external_id",
            "email_subject",
            "prompt_version",
            "model_name",
            "predicted_category",
            "confidence",
            "total_votes",
            "majority_category",
            "majority_votes",
            "needs_review",
        ]

        buffer = StringIO()
        writer = csv.writer(buffer)
        writer.writerow(header)
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)

        for sample in dataset:
            for prediction in sample["model_predictions"]:
                writer.writerow(
                    [
                        sample["sample_id"],
                        sample["external_id"],
                        sample.get("email_subject"),
                        sample["prompt_version"],
                        prediction["model_name"],
                        prediction["predicted_category"],
                        prediction.get("confidence"),
                        sample["total_votes"],
                        sample.get("majority_category"),
                        sample.get("majority_votes"),
                        sample.get("needs_review"),
                    ]
                )
                yield buffer.getvalue()
                buffer.seek(0)
                buffer.truncate(0)


_eval_service: CategorizationEvalService | None = None


def get_eval_service() -> CategorizationEvalService:
    global _eval_service
    if _eval_service is None:
        _eval_service = CategorizationEvalService()
    return _eval_service
