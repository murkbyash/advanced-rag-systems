"""
FastAPI Backend for Advanced RAG System
Production-ready API with comprehensive error handling
"""
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import os
import shutil
from pathlib import Path
import logging

from config import settings
from rag_engine import RAGEngine
from document_loader import DocumentLoader

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Advanced RAG System API",
    description="Production-grade Retrieval-Augmented Generation System",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG engine
rag_engine = None


# Pydantic models
class QueryRequest(BaseModel):
    question: str = Field(..., description="Question to ask")
    k: Optional[int] = Field(
        None, description="Number of documents to retrieve")
    use_cache: bool = Field(True, description="Whether to use cache")


class QueryResponse(BaseModel):
    answer: str
    sources: List[dict]
    search_method: Optional[str] = None
    num_sources: int
    query_time: float
    retrieval_time: Optional[float] = None
    generation_time: Optional[float] = None
    from_cache: bool


class UploadResponse(BaseModel):
    success: bool
    num_documents: Optional[int] = None
    num_chunks: Optional[int] = None
    processing_time: Optional[float] = None
    files_processed: Optional[List[str]] = None
    error: Optional[str] = None


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize RAG engine on startup"""
    global rag_engine
    try:
        logger.info("Starting up RAG Engine...")
        rag_engine = RAGEngine()
        logger.info("RAG Engine ready")
    except Exception as e:
        logger.error(f"Failed to initialize RAG Engine: {str(e)}")
        raise


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "rag_engine": "initialized" if rag_engine else "not initialized"
    }


# Upload documents
@app.post("/upload", response_model=UploadResponse)
async def upload_documents(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload and process documents

    Supports: PDF, TXT, DOCX, CSV, MD
    """
    if not rag_engine:
        raise HTTPException(
            status_code=500, detail="RAG engine not initialized")

    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    # Validate file count
    if len(files) > 10:
        raise HTTPException(
            status_code=400, detail="Maximum 10 files per upload")

    uploaded_paths = []

    try:
        # Save uploaded files
        for file in files:
            # Validate file extension
            file_ext = Path(file.filename).suffix.lower()
            if file_ext not in DocumentLoader.SUPPORTED_FORMATS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file type: {file_ext}"
                )

            # Validate file size
            file.file.seek(0, 2)  # Seek to end
            file_size_mb = file.file.tell() / (1024 * 1024)
            file.file.seek(0)  # Reset

            if file_size_mb > settings.MAX_UPLOAD_SIZE_MB:
                raise HTTPException(
                    status_code=400,
                    detail=f"File too large: {file.filename} ({file_size_mb:.2f}MB). Max: {settings.MAX_UPLOAD_SIZE_MB}MB"
                )

            # Save file
            file_path = settings.UPLOAD_DIR / file.filename
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            uploaded_paths.append(str(file_path))
            logger.info(f"Saved file: {file.filename}")

        # Process documents
        result = rag_engine.process_documents(uploaded_paths)

        return UploadResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing uploads: {str(e)}")
        # Cleanup on error
        for path in uploaded_paths:
            try:
                os.remove(path)
            except:
                pass

        raise HTTPException(status_code=500, detail=str(e))


# Query endpoint
@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query the RAG system

    Returns an answer based on indexed documents
    """
    if not rag_engine:
        raise HTTPException(
            status_code=500, detail="RAG engine not initialized")

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    try:
        result = rag_engine.query(
            question=request.question,
            k=request.k,
            use_cache=request.use_cache
        )

        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])

        return QueryResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Get system statistics
@app.get("/stats")
async def get_statistics():
    """Get system statistics and metrics"""
    if not rag_engine:
        raise HTTPException(
            status_code=500, detail="RAG engine not initialized")

    try:
        return rag_engine.get_stats()
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Clear all data
@app.post("/clear")
async def clear_all_data():
    """Clear all indexed documents and cache"""
    if not rag_engine:
        raise HTTPException(
            status_code=500, detail="RAG engine not initialized")

    try:
        rag_engine.clear_all()
        return {"success": True, "message": "All data cleared"}
    except Exception as e:
        logger.error(f"Error clearing data: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
