#!/usr/bin/env python
"""Batch categorization runner that evaluates every configured model."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable

from dotenv import load_dotenv


CURRENT_DIR = Path(__file__).resolve().parent
BACKEND_ROOT = CURRENT_DIR.parent
REPO_ROOT = BACKEND_ROOT.parent

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


from api.models import EmailCategory  # noqa: E402
from prompts.categorize import build_categorize_messages  # noqa: E402
from services.ai_service import AIService  # noqa: E402
from services.eval_service import get_eval_service  # noqa: E402
from services.openrouter_service import get_openrouter_service  # noqa: E402


def _load_env() -> None:
    load_dotenv(REPO_ROOT / ".env", override=False)
    load_dotenv(BACKEND_ROOT / ".env", override=False)


def _stable_external_id(email_text: str, prompt_version: str) -> str:
    digest = sha256(f"{prompt_version}\0{email_text}".encode("utf-8")).hexdigest()
    return str(uuid.uuid5(uuid.NAMESPACE_URL, digest))


def _normalize_input(record: Any) -> tuple[str | None, str]:
    if isinstance(record, str):
        return None, record
    if isinstance(record, dict):
        email_text = record.get("email_text") or record.get("text")
        if not email_text:
            raise ValueError("Missing email_text in input record")
        return record.get("email_subject"), email_text
    raise ValueError("Unsupported input format for email record")


@dataclass(slots=True)
class ModelPrediction:
    model_name: str
    category: str
    confidence: float | None
    raw_response: str
    latency_ms: int


def _categorize_email(
    model_name: str,
    email_text: str,
    ai_service: AIService,
    temperature: float = 0.3,
) -> ModelPrediction:
    openrouter = get_openrouter_service()
    messages = build_categorize_messages(email_text)

    start = time.perf_counter()
    response = openrouter.chat_completion(
        messages=[{"role": m.role, "content": m.content} for m in messages],
        model=model_name,
        temperature=temperature,
    )
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    raw_content = response.choices[0].message.content
    try:
        data = json.loads(raw_content)
        category = EmailCategory(data["category"].lower()).value
        confidence = float(data.get("confidence")) if data.get("confidence") is not None else None
    except Exception:  # noqa: BLE001
        category_enum, confidence = ai_service._fallback_categorize(raw_content)  # type: ignore[attr-defined]
        category = category_enum.value

    return ModelPrediction(
        model_name=model_name,
        category=category,
        confidence=confidence,
        raw_response=raw_content,
        latency_ms=elapsed_ms,
    )


def _write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row))
            fh.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run categorization across all models.")
    parser.add_argument("--input", required=True, help="Path to emails_to_categorize.json")
    parser.add_argument(
        "--output",
        default=str(BACKEND_ROOT / "evals" / "results" / f"categorization.jsonl"),
        help="Where to dump JSONL results",
    )
    parser.add_argument(
        "--models",
        nargs="*",
        help="Subset of model codes to evaluate (defaults to all configured models)",
    )
    parser.add_argument(
        "--prompt-version",
        default="categorize_v1",
        help="Prompt identifier stored alongside the sample",
    )
    parser.add_argument("--seed-db", action="store_true", help="Persist samples and predictions to the database")

    args = parser.parse_args()

    _load_env()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Input file not found: {input_path}")
        return 1

    with input_path.open("r", encoding="utf-8") as fh:
        emails = json.load(fh)

    normalized_inputs = [_normalize_input(item) for item in emails]

    openrouter = get_openrouter_service()
    available_models = list(openrouter.AVAILABLE_MODELS.keys())
    models = args.models or available_models
    invalid_models = [m for m in models if m not in available_models]
    if invalid_models:
        print(f"Unknown models: {', '.join(invalid_models)}")
        return 1

    ai_service = AIService()
    eval_service = get_eval_service() if args.seed_db else None

    jsonl_rows: list[dict[str, Any]] = []

    for email_subject, email_text in normalized_inputs:
        prompt_version = args.prompt_version
        external_id = _stable_external_id(email_text, prompt_version)

        sample_id = None

        predictions_for_sample: list[dict[str, Any]] = []

        for model_name in models:
            prediction = _categorize_email(model_name, email_text, ai_service)

            predictions_for_sample.append(
                {
                    "model_name": model_name,
                    "category": prediction.category,
                    "confidence": prediction.confidence,
                    "latency_ms": prediction.latency_ms,
                    "raw_response": prediction.raw_response,
                }
            )

            if eval_service and args.seed_db:
                if sample_id is None:
                    sample_id = eval_service.upsert_sample(
                        external_id=external_id,
                        email_subject=email_subject,
                        email_text=email_text,
                        prompt_version=prompt_version,
                    )

                eval_service.upsert_model_prediction(
                    sample_id=sample_id,
                    model_name=model_name,
                    predicted_category=prediction.category,
                    confidence=prediction.confidence,
                    latency_ms=prediction.latency_ms,
                    model_response={
                        "raw": prediction.raw_response,
                    },
                )

        jsonl_rows.append(
            {
                "external_id": external_id,
                "email_subject": email_subject,
                "email_text": email_text,
                "prompt_version": prompt_version,
                "predictions": predictions_for_sample,
            }
        )

    _write_jsonl(Path(args.output), jsonl_rows)
    print(f"Saved results to {args.output}")

    if args.seed_db:
        print("Database seeding complete.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
