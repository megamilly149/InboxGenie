import os
import json
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
import logging
from tqdm import tqdm

from llama_index.core import SimpleDirectoryReader, Document
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.extractors import TitleExtractor, QuestionsAnsweredExtractor
from llama_index.core.ingestion import IngestionPipeline
from llama_index.core.schema import MetadataMode
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.llms.cerebras import Cerebras


logger = logging.getLogger(__name__)


class EmailIngestionPipeline:
    """Handles document ingestion for the RAG pipeline."""

    def __init__(self):
        from core.rag_config import rag_config

        self.config = rag_config

        # Initialize primary LLM for metadata extraction
        self.cerebras_llm = Cerebras(
            model="gpt-oss-120b", api_key=os.getenv("CEREBRAS_API_KEY")
        )

        # Initialize optional Groq LLM for parallel extraction
        self.groq_llm = None
        groq_key = os.getenv("GROQ_API_KEY")
        if groq_key and self.config.enable_parallel_extraction:
            try:
                from llama_index.llms.groq import Groq  # type: ignore

                self.groq_llm = Groq(model="qwen-2.5-72b", api_key=groq_key)
                logger.info("Groq LLM initialized for parallel extraction")
            except Exception as e:  # noqa: BLE001
                logger.warning("Could not initialize Groq: %s", e)

        # Initialize embedding model
        self.embed_model = OpenAIEmbedding(
            model=self.config.embedding_model, api_key=os.getenv("OPENAI_API_KEY")
        )

        # Setup text splitter
        self.text_splitter = SentenceSplitter(
            separator=" ",
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
        )

        # Setup metadata extractors
        self._setup_extractors()

    def _setup_extractors(self) -> None:
        """Setup metadata extractors with optional multi-provider support."""
        try:
            # Fast mode: disable metadata extractors entirely
            if not getattr(self.config, "enable_metadata_extraction", True):
                logger.info("Metadata extraction disabled (fast mode)")
                self.title_extractors = []
                self.qa_extractors = []
                self.use_parallel = False
                return

            if self.groq_llm and self.config.enable_parallel_extraction:
                self.title_extractors = [
                    TitleExtractor(
                        llm=self.cerebras_llm, nodes=self.config.title_extractor_nodes
                    ),
                    TitleExtractor(
                        llm=self.groq_llm, nodes=self.config.title_extractor_nodes
                    ),
                ]
                self.qa_extractors = [
                    QuestionsAnsweredExtractor(
                        llm=self.cerebras_llm, questions=self.config.qa_extractor_questions
                    ),
                    QuestionsAnsweredExtractor(
                        llm=self.groq_llm, questions=self.config.qa_extractor_questions
                    ),
                ]
                self.use_parallel = True
            else:
                self.title_extractors = [
                    TitleExtractor(
                        llm=self.cerebras_llm, nodes=self.config.title_extractor_nodes
                    )
                ]
                self.qa_extractors = [
                    QuestionsAnsweredExtractor(
                        llm=self.cerebras_llm, questions=self.config.qa_extractor_questions
                    )
                ]
                self.use_parallel = False
        except Exception as e:  # noqa: BLE001
            # In test/mocked environments, fall back to splitter-only pipeline
            logger.warning("Metadata extractors disabled due to: %s", e)
            self.title_extractors = []
            self.qa_extractors = []
            self.use_parallel = False

    def _get_pipeline_transformations(self, batch_index: int = 0):
        transformations = [self.text_splitter]
        if self.title_extractors and self.qa_extractors:
            if self.use_parallel:
                extractor_index = batch_index % len(self.title_extractors)
                transformations.append(self.title_extractors[extractor_index])
                transformations.append(self.qa_extractors[extractor_index])
            else:
                transformations.append(self.title_extractors[0])
                transformations.append(self.qa_extractors[0])
        return transformations

    def process_json_file(
        self,
        file_path: str,
        batch_size: int = 5,
        on_batch_complete: Optional[Callable[[List[Dict[str, Any]]], None]] = None,
        skip_emails: Optional[set] = None,
    ) -> List[Dict[str, Any]]:
        """Process JSON file with email data in batches with incremental commits.
        
        Args:
            file_path: Path to JSON file
            batch_size: Number of emails to process before committing
            on_batch_complete: Callback function to handle batch (e.g., save to DB)
            skip_emails: Set of email IDs to skip (for resume capability)
        """
        with open(file_path, "r") as f:
            data = json.load(f)

        all_chunks: List[Dict[str, Any]] = []
        batch_chunks: List[Dict[str, Any]] = []
        emails_in_batch = 0
        skip_emails = skip_emails or set()
        
        # Count total emails for progress bar
        total_emails = sum(len(p.get("emails", [])) for p in data.get("personas", []))
        processed_emails = 0
        
        # Suppress LlamaIndex progress bars
        os.environ["TOKENIZERS_PARALLELISM"] = "false"
        import warnings
        warnings.filterwarnings("ignore", message=".*tqdm.*")
        
        # Create main progress bar
        with tqdm(total=total_emails, desc="Processing emails", unit="email") as pbar:
            for persona in data.get("personas", []):
                email_address = persona.get("email_address")
                persona_desc = f" [{email_address}]"
                
                for email in persona.get("emails", []):
                    # Create unique email ID for skip checking
                    email_id = f"{email_address}:{email.get('subject', '')}:{email.get('sender_email', '')}"
                    
                    if email_id in skip_emails:
                        pbar.update(1)
                        processed_emails += 1
                        continue
                    
                    # Update progress bar description
                    pbar.set_description(f"Processing email {processed_emails + 1}/{total_emails}{persona_desc}")
                    
                    doc_content = f"Subject: {email.get('subject', 'No Subject')}\n\n"
                    doc_content += f"From: {email.get('sender_email', 'Unknown')}\n"
                    doc_content += f"To: {email.get('receiver_email', email_address)}\n\n"
                    doc_content += email.get("message", "")

                    # Include all JSON metadata
                    metadata = {
                        "email": email_address,
                        "sender_email": email.get("sender_email"),
                        "receiver_email": email.get("receiver_email"),
                        "subject": email.get("subject"),
                        "category": email.get("category"),
                        "file_type": "json_email",
                        "email_id": email_id,  # For tracking
                    }

                    doc = Document(text=doc_content, metadata=metadata)
                    chunks = self._process_document(doc, email_address)
                    batch_chunks.extend(chunks)
                    all_chunks.extend(chunks)
                    
                    emails_in_batch += 1
                    processed_emails += 1
                    pbar.update(1)
                    
                    # Commit batch if size reached
                    if emails_in_batch >= batch_size and on_batch_complete:
                        pbar.set_description(f"Saving batch of {len(batch_chunks)} chunks...")
                        on_batch_complete(batch_chunks)
                        batch_chunks = []
                        emails_in_batch = 0
            
            # Process remaining batch
            if batch_chunks and on_batch_complete:
                pbar.set_description(f"Saving final batch of {len(batch_chunks)} chunks...")
                on_batch_complete(batch_chunks)

        return all_chunks

    def process_file(self, file_path: str, email: str) -> List[Dict[str, Any]]:
        """Process a single file (PDF, DOCX, TXT, MD)."""
        documents = SimpleDirectoryReader(input_files=[file_path]).load_data()

        all_chunks: List[Dict[str, Any]] = []
        for doc in documents:
            doc.metadata["email"] = email
            doc.metadata["file_path"] = str(file_path)
            doc.metadata["file_name"] = Path(file_path).name
            doc.metadata["file_type"] = Path(file_path).suffix.lower()

            chunks = self._process_document(doc, email)
            all_chunks.extend(chunks)

        return all_chunks

    def process_folder(self, folder_path: str, email: Optional[str] = None) -> List[Dict[str, Any]]:
        """Process all files in a folder."""
        if email is None:
            from core.rag_config import rag_config

            email = rag_config.default_email

        documents = SimpleDirectoryReader(input_dir=folder_path).load_data()
        all_chunks: List[Dict[str, Any]] = []
        for i, doc in enumerate(documents):
            doc.metadata["email"] = email
            doc.metadata["file_type"] = "folder_document"
            chunks = self._process_document(doc, email, batch_index=i)
            all_chunks.extend(chunks)

        return all_chunks

    def _process_document(self, doc: Document, email: str, batch_index: int = 0) -> List[Dict[str, Any]]:
        """Process a single document through the pipeline and return DB rows."""
        doc.text_template = "Metadata:\n{metadata_str}\n---\nContent:\n{content}"
        if "page_label" not in doc.excluded_embed_metadata_keys:
            doc.excluded_embed_metadata_keys.append("page_label")

        pipeline = IngestionPipeline(transformations=self._get_pipeline_transformations(batch_index))
        nodes = pipeline.run(documents=[doc], in_place=True, show_progress=False)

        chunks: List[Dict[str, Any]] = []
        # Batch embedding for speed
        texts_to_embed = [n.get_content(metadata_mode=MetadataMode.EMBED) for n in nodes]
        embeddings = self._embed_texts(texts_to_embed)
        for node, embedding in zip(nodes, embeddings):
            chunk_data: Dict[str, Any] = {
                "email": email,
                "chunk_id": node.node_id,
                "content": node.get_content(metadata_mode=MetadataMode.NONE),
                "embedding": embedding,
                "metadata": {
                    **node.metadata,
                    "document_title": node.metadata.get("document_title", "Untitled"),
                    "questions_answered": node.metadata.get(
                        "questions_this_excerpt_can_answer", []
                    ),
                    "ref_doc_id": getattr(node, "ref_doc_id", None),
                },
            }
            chunks.append(chunk_data)

        return chunks

    def _embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed texts in batches for speed, with safe fallback."""
        batch_size = getattr(self.config, "embedding_batch_size", 64)
        embeddings: List[List[float]] = []
        try:
            # Use batch API if available
            if hasattr(self.embed_model, "get_text_embedding_batch"):
                for i in range(0, len(texts), batch_size):
                    batch = texts[i : i + batch_size]
                    emb_batch = self.embed_model.get_text_embedding_batch(batch)  # type: ignore[attr-defined]
                    embeddings.extend(emb_batch)
                return embeddings
        except Exception as e:  # noqa: BLE001
            logger.warning("Batch embedding disabled due to: %s", e)

        for t in texts:
            embeddings.append(self.embed_model.get_text_embedding(t))
        return embeddings


