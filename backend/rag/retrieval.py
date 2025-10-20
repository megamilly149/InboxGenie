from typing import List, Dict, Any, Optional
import os
import logging
from dotenv import load_dotenv

from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.core.llms import ChatMessage

from database.supabase_client import SupabaseVectorClient
from services.openrouter_service import get_openrouter_service

# Load environment variables
load_dotenv()


logger = logging.getLogger(__name__)


class EmailRetrieval:
    """Handles RAG retrieval and response generation."""

    def __init__(
        self,
        model: Optional[str] = None,
        threshold: Optional[float] = None,
        max_results: Optional[int] = None,
    ):
        """
        Initialize email retrieval service.

        Args:
            model: Optional model code (defaults to gpt-oss-120b)
            threshold: Optional similarity threshold (defaults to config)
            max_results: Optional max results (defaults to config)
        """
        from core.rag_config import rag_config

        self.config = rag_config

        # Get API keys with error checking
        openai_key = os.getenv("OPENAI_API_KEY")

        if not openai_key:
            logger.error("OPENAI_API_KEY not found in environment")
            raise ValueError("OPENAI_API_KEY not found in environment variables")

        # Use OpenAI for embeddings (no change here)
        self.embed_model = OpenAIEmbedding(
            model=self.config.embedding_model, api_key=openai_key
        )

        # Use OpenRouter for LLM completion
        self.openrouter = get_openrouter_service()
        self.model = model or self.openrouter.DEFAULT_MODEL

        self.db_client = SupabaseVectorClient()
        self.similarity_threshold = threshold or self.config.similarity_threshold
        self.max_results = max_results or self.config.max_results

    def query(self, question: str, email: str) -> Dict[str, Any]:
        """Query the email knowledge base and generate a response."""
        query_embedding = self.embed_model.get_text_embedding(question)
        search_results = self.db_client.similarity_search(
            query_embedding=query_embedding,
            email=email,
            threshold=self.similarity_threshold,
            limit=self.max_results,
        )

        if not search_results:
            return {"answer": "No relevant documents found for your question.", "chunks": [], "similarity_scores": []}

        context_parts: List[str] = []
        chunks_info: List[Dict[str, Any]] = []
        similarity_scores: List[float] = []

        for result in search_results:
            context_parts.append(result.get("content", ""))
            chunk_info = {
                "chunk_id": result.get("chunk_id"),
                "content": result.get("content"),
                "metadata": result.get("metadata", {}),
                "title": result.get("metadata", {}).get("document_title", "Untitled"),
                "subject": result.get("metadata", {}).get("subject"),
                "sender": result.get("metadata", {}).get("sender_email"),
                "category": result.get("metadata", {}).get("category"),
            }
            chunks_info.append(chunk_info)
            similarity_scores.append(float(result.get("similarity", 0)))

        combined_context = "\n\n---\n\n".join(context_parts)
        answer = self._generate_answer(question, combined_context)
        return {"answer": answer, "chunks": chunks_info, "similarity_scores": similarity_scores}

    def _generate_answer(self, question: str, context: str) -> str:
        """Generate answer using OpenRouter."""
        prompt = (
            "You are InboxGenie, an AI assistant helping users with their email queries.\n\n"
            "Use the following context from the user's emails to answer their question.\n"
            "If the context doesn't contain enough information to answer the question, say so clearly.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Instructions:\n"
            "- Be concise and direct\n"
            "- Reference specific emails or senders when relevant\n"
            "- If information is partial, mention what you found and what's missing\n"
            "- Do not make up information not present in the context\n"
        )

        messages = [
            {"role": "system", "content": "You are InboxGenie, a helpful email assistant."},
            {"role": "user", "content": prompt},
        ]

        try:
            response = self.openrouter.chat_completion(messages=messages, model=self.model)
            return response.choices[0].message.content.strip()
        except Exception as e:  # noqa: BLE001
            logger.error("Error generating answer: %s", e)
            return "An error occurred while generating the response. Please try again."


