#!/usr/bin/env python
"""
Script to ingest sample data from the data folder.
"""

import os
import sys
import time
import argparse
from pathlib import Path

from dotenv import load_dotenv

# Ensure package root is importable when running as a script
CURRENT_DIR = Path(__file__).resolve().parent
BACKEND_ROOT = CURRENT_DIR.parent
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
	sys.path.insert(0, str(BACKEND_ROOT))

from rag.ingestion import EmailIngestionPipeline
from database.supabase_client import SupabaseVectorClient


def _load_env() -> None:
	"""Load environment variables from backend/.env then repo/.env (non-fatal)."""
	backend_env = BACKEND_ROOT / ".env"
	repo_env = REPO_ROOT / ".env"
	if backend_env.exists():
		load_dotenv(backend_env, override=False)
	if repo_env.exists():
		load_dotenv(repo_env, override=False)


def _find_data_dir() -> Path | None:
	"""Find data directory in backend/data or repo_root/data."""
	candidates = [BACKEND_ROOT / "data", REPO_ROOT / "data"]
	for p in candidates:
		if p.exists():
			return p
	return None


def _validate_env() -> list[str]:
	missing: list[str] = []
	# Always required for embedding and LLM
	for k in ["OPENAI_API_KEY", "CEREBRAS_API_KEY"]:
		if not os.getenv(k):
			missing.append(k)

	# DB connectivity: allow either REST (Supabase) OR direct Postgres URL
	has_rest = bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_KEY"))
	has_psql = bool(os.getenv("DIRECT_URL") or os.getenv("DATABASE_URL"))

	if not (has_rest or has_psql):
		# If neither provided, show both REST vars as missing hint
		if not os.getenv("SUPABASE_URL"):
			missing.append("SUPABASE_URL or DIRECT_URL/DATABASE_URL")
		if not os.getenv("SUPABASE_SERVICE_KEY"):
			missing.append("SUPABASE_SERVICE_KEY or DIRECT_URL/DATABASE_URL")

	return missing


def ingest_sample_data(source: str = "both", limit_files: int | None = None, fast: bool = False, resume: bool = True) -> bool:
	"""Ingest sample data from the repository data folder with batch processing.
	
	Args:
		source: "json", "files", or "both" - what to ingest
		limit_files: Limit number of files to process from data/files
		fast: Enable fast mode (no metadata extraction)
		resume: Skip already-processed emails
	"""
	_load_env()
	# Optional fast mode override
	if fast:
		os.environ["RAG_FAST"] = "1"
		os.environ.setdefault("RAG_EMBED_BATCH_SIZE", "256")

	data_dir = _find_data_dir()
	if data_dir is None:
		print("Data directory not found. Expected at backend/data or ../data")
		return False

	missing = _validate_env()
	if missing:
		print("Missing required environment variables: " + ", ".join(missing))
		print("Create backend/.env or export them in your shell and retry.")
		return False

	try:
		pipeline = EmailIngestionPipeline()
		db_client = SupabaseVectorClient()

		# Get already processed emails for resume capability
		skip_emails = set()
		if resume:
			print("Checking for already processed emails...")
			skip_emails = db_client.get_processed_emails()
			if skip_emails:
				print(f"  Found {len(skip_emails)} already processed emails, will skip them")

		total_chunks_saved = 0
		start_time = time.time()

		# Define batch save callback
		def save_batch(chunks: list) -> None:
			nonlocal total_chunks_saved
			if chunks:
				success = db_client.batch_insert_documents(chunks, batch_size=100)
				if success:
					total_chunks_saved += len(chunks)
					print(f"  ✓ Saved {len(chunks)} chunks (total: {total_chunks_saved})")
				else:
					print(f"  ✗ Failed to save batch of {len(chunks)} chunks")

		# Ingest JSON with batch processing
		if source in ("json", "both"):
			json_file = data_dir / "data.json"
			if json_file.exists():
				print(f"\n📧 Processing emails from {json_file}...")
				print("  Using batch size of 5 emails with incremental saves")
				
				# Process with batch callback
				all_chunks = pipeline.process_json_file(
					str(json_file),
					batch_size=5,
					on_batch_complete=save_batch,
					skip_emails=skip_emails
				)
				
				print(f"\n✓ JSON processing complete: {len(all_chunks)} total chunks generated")

		# Ingest files folder (keeping old behavior for now)
		if source in ("files", "both"):
			files_dir = data_dir / "files"
			if files_dir.exists():
				print(f"\n📁 Processing files in {files_dir}...")
				file_chunks = []
				
				if limit_files is not None and limit_files > 0:
					# Select only first N files deterministically
					file_paths = sorted([p for p in files_dir.iterdir() if p.is_file()])[:limit_files]
					for fp in file_paths:
						chunks = pipeline.process_file(
							str(fp), 
							email=os.getenv("RAG_DEFAULT_EMAIL", "meaganprice@student.fullsail.edu")
						)
						file_chunks.extend(chunks)
					print(f"  Processed {len(file_chunks)} chunks from {len(file_paths)} files")
				else:
					file_chunks = pipeline.process_folder(str(files_dir))
					print(f"  Processed {len(file_chunks)} chunks from all files")
				
				# Save file chunks
				if file_chunks:
					save_batch(file_chunks)

		elapsed = time.time() - start_time
		print(f"\n" + "="*50)
		print(f"✅ Ingestion complete!")
		print(f"  Total chunks saved: {total_chunks_saved}")
		print(f"  Total time: {elapsed:.1f}s")
		print(f"  Average speed: {total_chunks_saved/elapsed:.1f} chunks/second" if elapsed > 0 else "")
		print("="*50)

		return True
		
	except KeyboardInterrupt:
		print("\n\n⚠️  Ingestion interrupted by user")
		print(f"  Chunks saved so far: {total_chunks_saved}")
		print("  Run again with --resume to continue from where you left off")
		return False
		
	except Exception as e:  # noqa: BLE001
		import traceback
		print(f"\n❌ Error during ingestion: {e}")
		print("\nFull error trace:")
		traceback.print_exc()
		return False


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description="Ingest sample data for RAG")
	parser.add_argument("--source", choices=["json", "files", "both"], default="both")
	parser.add_argument("--limit-files", type=int, default=None, help="Limit number of files from data/files")
	parser.add_argument("--fast", action="store_true", help="Enable fast mode (no metadata extraction, larger embed batches)")
	parser.add_argument("--no-resume", action="store_true", help="Start fresh, don't skip already-processed emails")
	args = parser.parse_args()

	ingest_sample_data(source=args.source, limit_files=args.limit_files, fast=args.fast, resume=not args.no_resume)


