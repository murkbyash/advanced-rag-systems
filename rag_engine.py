"""
RAG Engine - Core Retrieval-Augmented Generation System
Combines all components for intelligent Q&A
"""
from typing import List, Dict, Any, Tuple
import time
from langchain.schema import Document
from mistralai import Mistral
import logging

from config import settings
from document_loader import DocumentLoader
from chunking import SemanticChunker
from vector_store import VectorStore
from hybrid_search import HybridSearcher
from cache import CacheManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RAGEngine:
    """Main RAG engine orchestrating all components"""
    
    def __init__(self):
        """Initialize RAG engine"""
        logger.info("Initializing RAG Engine...")
        
        # Initialize components
        self.document_loader = DocumentLoader()
        self.chunker = SemanticChunker(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
        self.vector_store = VectorStore()
        self.hybrid_searcher = HybridSearcher(alpha=0.5)
        self.cache_manager = CacheManager()
        
        # Initialize LLM
        if not settings.MISTRAL_API_KEY:
            raise ValueError("MISTRAL_API_KEY not set. Please set it in .env file")
        
        self.mistral_client = Mistral(api_key=settings.MISTRAL_API_KEY)
        
        logger.info("RAG Engine initialized successfully")
    
    def process_documents(self, file_paths: List[str]) -> Dict[str, Any]:
        """
        Process and index documents
        
        Args:
            file_paths: List of document file paths
            
        Returns:
            Processing statistics
        """
        start_time = time.time()
        
        logger.info(f"Processing {len(file_paths)} document(s)...")
        
        # Load documents
        documents = self.document_loader.load_multiple_documents(file_paths)
        
        if not documents:
            return {
                "success": False,
                "error": "No documents loaded",
                "processing_time": time.time() - start_time
            }
        
        # Chunk documents
        chunked_docs = self.chunker.chunk_documents(documents)
        
        # Add to vector store
        self.vector_store.add_documents(chunked_docs)
        
        # Index for hybrid search
        self.hybrid_searcher.index_documents(chunked_docs)
        
        processing_time = time.time() - start_time
        
        stats = {
            "success": True,
            "num_documents": len(documents),
            "num_chunks": len(chunked_docs),
            "processing_time": round(processing_time, 2),
            "files_processed": [str(fp) for fp in file_paths]
        }
        
        logger.info(f"Processing complete: {stats}")
        
        return stats
    
    def query(
        self, 
        question: str, 
        k: int = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Answer a question using RAG
        
        Args:
            question: User question
            k: Number of documents to retrieve (default from settings)
            use_cache: Whether to use cache
            
        Returns:
            Answer with metadata
        """
        start_time = time.time()
        k = k or settings.TOP_K_RESULTS
        
        logger.info(f"Processing query: '{question[:100]}...'")
        
        # Check cache
        if use_cache:
            cached_result = self.cache_manager.get(question, k)
            if cached_result:
                cached_result['from_cache'] = True
                cached_result['query_time'] = round(time.time() - start_time, 3)
                return cached_result
        
        try:
            # Retrieve relevant documents
            retrieval_start = time.time()
            
            if settings.USE_HYBRID_SEARCH:
                # Dense search
                dense_results = self.vector_store.similarity_search(question, k=k)
                
                # Hybrid search
                relevant_docs = self.hybrid_searcher.hybrid_search(
                    question, 
                    dense_results, 
                    k=k
                )
                search_method = "hybrid"
            else:
                # Dense search only
                relevant_docs = self.vector_store.similarity_search(question, k=k)
                search_method = "dense"
            
            retrieval_time = time.time() - retrieval_start
            
            if not relevant_docs:
                return {
                    "answer": "I don't have any relevant information to answer this question.",
                    "sources": [],
                    "query_time": round(time.time() - start_time, 3),
                    "retrieval_time": round(retrieval_time, 3),
                    "from_cache": False
                }
            
            # Prepare context
            context = self._prepare_context(relevant_docs)
            
            # Generate answer using Mistral
            generation_start = time.time()
            
            system_prompt = """You are a helpful AI assistant that answers questions based on the provided context.

Instructions:
- Answer the question using ONLY the information from the context below
- If the context doesn't contain relevant information, say so clearly
- Be concise but thorough
- Cite specific parts of the context when possible
- If you're uncertain, express that uncertainty"""

            user_prompt = f"""Context:
{context}

Question: {question}

Answer:"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]

            response = self.mistral_client.chat.complete(
                model=settings.LLM_MODEL,
                messages=messages,
                temperature=settings.TEMPERATURE,
                max_tokens=settings.MAX_TOKENS
            )
            
            answer = response.choices[0].message.content
            
            generation_time = time.time() - generation_start
            
            # Prepare result
            result = {
                "answer": answer,
                "sources": self._extract_sources(relevant_docs),
                "search_method": search_method,
                "num_sources": len(relevant_docs),
                "query_time": round(time.time() - start_time, 3),
                "retrieval_time": round(retrieval_time, 3),
                "generation_time": round(generation_time, 3),
                "from_cache": False
            }
            
            # Cache result
            if use_cache:
                self.cache_manager.set(question, result, k)
            
            logger.info(f"Query completed in {result['query_time']}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            return {
                "error": str(e),
                "answer": "An error occurred while processing your question.",
                "query_time": round(time.time() - start_time, 3)
            }
    
    def _prepare_context(self, relevant_docs: List[Tuple[Document, float]]) -> str:
        """Prepare context from retrieved documents"""
        context_parts = []
        
        for i, (doc, score) in enumerate(relevant_docs, 1):
            source = doc.metadata.get('source', 'Unknown')
            page = doc.metadata.get('page', '')
            page_info = f" (Page {page})" if page else ""
            
            context_parts.append(
                f"[Source {i}: {source}{page_info} | Relevance: {score:.2f}]\n"
                f"{doc.page_content}\n"
            )
        
        return "\n---\n".join(context_parts)
    
    def _extract_sources(self, relevant_docs: List[Tuple[Document, float]]) -> List[Dict[str, Any]]:
        """Extract source information from documents"""
        sources = []
        
        for doc, score in relevant_docs:
            sources.append({
                "source": doc.metadata.get('source', 'Unknown'),
                "page": doc.metadata.get('page'),
                "file_type": doc.metadata.get('file_type', 'unknown'),
                "relevance_score": round(score, 3),
                "preview": doc.page_content[:200] + "..."
            })
        
        return sources
    
    def get_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        return {
            "vector_store": self.vector_store.get_stats(),
            "cache": self.cache_manager.get_stats(),
            "configuration": {
                "chunk_size": settings.CHUNK_SIZE,
                "chunk_overlap": settings.CHUNK_OVERLAP,
                "top_k": settings.TOP_K_RESULTS,
                "llm_model": settings.LLM_MODEL,
                "embedding_model": settings.EMBEDDING_MODEL,
                "hybrid_search": settings.USE_HYBRID_SEARCH
            }
        }
    
    def clear_all(self) -> None:
        """Clear all data"""
        self.vector_store.delete_collection()
        self.cache_manager.clear()
        logger.info("All data cleared")
