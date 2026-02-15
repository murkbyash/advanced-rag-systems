"""
Hybrid Search Module
Combines dense (semantic) and sparse (keyword) search
"""
from typing import List, Tuple
from langchain.schema import Document
from rank_bm25 import BM25Okapi
import numpy as np
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HybridSearcher:
    """Hybrid search combining dense and sparse retrieval"""
    
    def __init__(self, alpha: float = 0.5):
        """
        Initialize hybrid searcher
        
        Args:
            alpha: Weight for dense search (1-alpha for sparse)
                  0.5 = equal weight, 1.0 = only dense, 0.0 = only sparse
        """
        self.alpha = alpha
        self.bm25 = None
        self.documents = []
        self.tokenized_docs = []
    
    def index_documents(self, documents: List[Document]):
        """
        Index documents for BM25 sparse search
        
        Args:
            documents: List of Document objects
        """
        self.documents = documents
        
        # Tokenize documents for BM25
        self.tokenized_docs = [
            doc.page_content.lower().split() 
            for doc in documents
        ]
        
        # Create BM25 index
        if self.tokenized_docs:
            self.bm25 = BM25Okapi(self.tokenized_docs)
            logger.info(f"Indexed {len(documents)} documents for sparse search")
    
    def sparse_search(self, query: str, k: int = 5) -> List[Tuple[Document, float]]:
        """
        Perform sparse (BM25) search
        
        Args:
            query: Search query
            k: Number of results to return
            
        Returns:
            List of (Document, score) tuples
        """
        if not self.bm25:
            return []
        
        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)
        
        # Get top k indices
        top_k_indices = np.argsort(scores)[::-1][:k]
        
        results = [
            (self.documents[i], float(scores[i])) 
            for i in top_k_indices
        ]
        
        return results
    
    def hybrid_search(
        self, 
        query: str, 
        dense_results: List[Tuple[Document, float]], 
        k: int = 5
    ) -> List[Tuple[Document, float]]:
        """
        Combine dense and sparse search results
        
        Args:
            query: Search query
            dense_results: Results from dense (vector) search
            k: Number of results to return
            
        Returns:
            List of (Document, score) tuples sorted by hybrid score
        """
        # Get sparse results
        sparse_results = self.sparse_search(query, k=k*2)
        
        # Normalize scores
        dense_scores = self._normalize_scores([score for _, score in dense_results])
        sparse_scores = self._normalize_scores([score for _, score in sparse_results])
        
        # Combine results
        combined_scores = {}
        
        # Add dense results
        for (doc, _), norm_score in zip(dense_results, dense_scores):
            doc_id = id(doc)
            combined_scores[doc_id] = {
                'doc': doc,
                'score': self.alpha * norm_score
            }
        
        # Add sparse results
        for (doc, _), norm_score in zip(sparse_results, sparse_scores):
            doc_id = id(doc)
            if doc_id in combined_scores:
                combined_scores[doc_id]['score'] += (1 - self.alpha) * norm_score
            else:
                combined_scores[doc_id] = {
                    'doc': doc,
                    'score': (1 - self.alpha) * norm_score
                }
        
        # Sort by combined score
        sorted_results = sorted(
            combined_scores.values(),
            key=lambda x: x['score'],
            reverse=True
        )
        
        # Return top k
        return [(item['doc'], item['score']) for item in sorted_results[:k]]
    
    def _normalize_scores(self, scores: List[float]) -> List[float]:
        """Normalize scores to [0, 1] range"""
        if not scores:
            return []
        
        min_score = min(scores)
        max_score = max(scores)
        
        if max_score == min_score:
            return [1.0] * len(scores)
        
        return [
            (score - min_score) / (max_score - min_score)
            for score in scores
        ]
