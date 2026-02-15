from typing import List, Tuple
from langchain_community.vectorstores import Chroma
from langchain.schema import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
import chromadb

from config import settings


class VectorStore:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL
        )

        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR
        )

        self.db = Chroma(
            client=self.client,
            collection_name=settings.CHROMA_COLLECTION_NAME,
            embedding_function=self.embeddings
        )

    def add_documents(self, documents: List[Document]) -> None:
        self.db.add_documents(documents)

    def similarity_search(
        self, query: str, k: int
    ) -> List[Tuple[Document, float]]:
        return self.db.similarity_search_with_score(query, k=k)

    def delete_collection(self) -> None:
        self.client.delete_collection(name=settings.CHROMA_COLLECTION_NAME)

    def get_stats(self):
        collection = self.client.get_collection(
            name=settings.CHROMA_COLLECTION_NAME)
        return {
            "collection": settings.CHROMA_COLLECTION_NAME,
            "num_documents": collection.count()
        }
