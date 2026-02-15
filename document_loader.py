"""
Document Loader Module
Supports: PDF, TXT, DOCX, CSV, MD
"""
import os
from typing import List
from pathlib import Path
import logging

from langchain.schema import Document
from pypdf import PdfReader
import docx
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentLoader:
    """Load documents from various file formats"""
    
    SUPPORTED_FORMATS = {'.pdf', '.txt', '.docx', '.csv', '.md'}
    
    def __init__(self):
        self.loaders = {
            '.pdf': self._load_pdf,
            '.txt': self._load_txt,
            '.docx': self._load_docx,
            '.csv': self._load_csv,
            '.md': self._load_md,
        }
    
    def load_document(self, file_path: str) -> List[Document]:
        """Load a document from file path"""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        extension = path.suffix.lower()
        
        if extension not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported file format: {extension}. "
                f"Supported: {', '.join(self.SUPPORTED_FORMATS)}"
            )
        
        logger.info(f"Loading document: {path.name}")
        
        try:
            loader_func = self.loaders[extension]
            documents = loader_func(path)
            logger.info(f"Loaded {len(documents)} document chunks from {path.name}")
            return documents
        except Exception as e:
            logger.error(f"Error loading {path.name}: {str(e)}")
            raise
    
    def _load_pdf(self, path: Path) -> List[Document]:
        """Load PDF file"""
        documents = []
        reader = PdfReader(str(path))
        
        for page_num, page in enumerate(reader.pages, 1):
            text = page.extract_text()
            if text.strip():
                documents.append(Document(
                    page_content=text,
                    metadata={
                        "source": path.name,
                        "page": page_num,
                        "total_pages": len(reader.pages),
                        "file_type": "pdf"
                    }
                ))
        
        return documents
    
    def _load_txt(self, path: Path) -> List[Document]:
        """Load TXT file"""
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return [Document(
            page_content=text,
            metadata={"source": path.name, "file_type": "txt"}
        )]
    
    def _load_docx(self, path: Path) -> List[Document]:
        """Load DOCX file"""
        doc = docx.Document(str(path))
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        text = "\n".join(paragraphs)
        
        return [Document(
            page_content=text,
            metadata={
                "source": path.name,
                "paragraphs": len(paragraphs),
                "file_type": "docx"
            }
        )]
    
    def _load_csv(self, path: Path) -> List[Document]:
        """Load CSV file"""
        df = pd.read_csv(path)
        
        text_content = f"CSV Data from {path.name}\n\n"
        text_content += f"Columns: {', '.join(df.columns)}\n"
        text_content += f"Total Rows: {len(df)}\n\n"
        text_content += df.to_string(index=False)
        
        return [Document(
            page_content=text_content,
            metadata={
                "source": path.name,
                "rows": len(df),
                "columns": len(df.columns),
                "file_type": "csv"
            }
        )]
    
    def _load_md(self, path: Path) -> List[Document]:
        """Load Markdown file"""
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return [Document(
            page_content=text,
            metadata={"source": path.name, "file_type": "md"}
        )]
    
    def load_multiple_documents(self, file_paths: List[str]) -> List[Document]:
        """Load multiple documents"""
        all_documents = []
        
        for file_path in file_paths:
            try:
                documents = self.load_document(file_path)
                all_documents.extend(documents)
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {str(e)}")
                continue
        
        return all_documents
