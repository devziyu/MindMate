from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging
import hashlib
from pathlib import Path

logger = logging.getLogger(__name__)

class DocumentType(Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MD = "md"

@dataclass
class UploadedFile:
    filename: str
    content: str
    doc_type: DocumentType
    file_hash: str
    size: int
    metadata: Dict = None

class DocumentParser:
    async def parse_pdf(self, file_path: str) -> str:
        import pypdf
        with open(file_path, "rb") as f:
            reader = pypdf.PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\\n"
        return text

    async def parse_docx(self, file_path: str) -> str:
        from docx import Document
        doc = Document(file_path)
        text = "\\n".join([para.text for para in doc.paragraphs])
        return text

    async def parse_text(self, file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    async def parse(self, file_path: str, doc_type: DocumentType) -> str:
        if doc_type == DocumentType.PDF:
            return await self.parse_pdf(file_path)
        elif doc_type == DocumentType.DOCX:
            return await self.parse_docx(file_path)
        else:
            return await self.parse_text(file_path)

class TextChunker:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    async def chunk(self, text: str) -> List[Dict[str, Any]]:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
        )
        chunks = splitter.split_text(text)
        return [
            {
                "content": chunk,
                "chunk_index": i,
                "chunk_size": len(chunk)
            }
            for i, chunk in enumerate(chunks)
        ]

class UploadManager:
    def __init__(self, upload_dir: str = "./data/uploads"):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.parser = DocumentParser()
        self.chunker = TextChunker()
        self._uploaded_files: Dict[str, UploadedFile] = {}

    async def upload_file(self, file_path: str) -> UploadedFile:
        path = Path(file_path)
        ext = path.suffix.lower().lstrip(".")
        try:
            doc_type = DocumentType(ext)
        except ValueError:
            doc_type = DocumentType.TXT
        content = await self.parser.parse(file_path, doc_type)
        file_hash = hashlib.md5(content.encode()).hexdigest()
        uploaded_file = UploadedFile(
            filename=path.name,
            content=content,
            doc_type=doc_type,
            file_hash=file_hash,
            size=len(content)
        )
        self._uploaded_files[file_hash] = uploaded_file
        logger.info(f"Uploaded file: {path.name} ({len(content)} chars)")
        return uploaded_file

    async def process_and_index(self, file_path: str, vector_store, embedding_service) -> Dict:
        uploaded = await self.upload_file(file_path)
        chunks = await self.chunker.chunk(uploaded.content)
        texts = [c["content"] for c in chunks]
        embeddings = await embedding_service.embed_texts(texts)
        metadatas = [
            {
                "filename": uploaded.filename,
                "chunk_index": c["chunk_index"],
                "file_hash": uploaded.file_hash
            }
            for c in chunks
        ]
        ids = await vector_store.add_vectors(embeddings, texts, metadatas)
        return {
            "file_hash": uploaded.file_hash,
            "chunks_indexed": len(chunks),
            "vector_ids": ids
        }
