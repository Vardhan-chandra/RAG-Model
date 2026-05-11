import os
from pathlib import Path
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".c", ".cs",
    ".go", ".rs", ".php", ".rb", ".sh", ".sql", ".html", ".css",
    ".json", ".yaml", ".yml", ".xml", ".md", ".txt", ".env.example",
    ".toml", ".ini", ".cfg",
}


def _load_pdf(file_path: str) -> str:
    try:
        import pdfplumber
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += (page.extract_text() or "") + "\n"
        return text
    except Exception as e:
        logger.error(f"PDF load failed {file_path}: {e}")
        return ""


def _load_word(file_path: str) -> str:
    try:
        from docx import Document
        doc = Document(file_path)
        return "\n".join(para.text for para in doc.paragraphs)
    except Exception as e:
        logger.error(f"Word load failed {file_path}: {e}")
        return ""


def _load_text(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Text load failed {file_path}: {e}")
        return ""


def load_all_files(directory: str) -> List[Dict[str, str]]:
    documents = []
    for root, _, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            ext = Path(file).suffix.lower()

            if ext == ".pdf":
                text = _load_pdf(file_path)
                doc_type = "pdf"
            elif ext in {".docx", ".doc"}:
                text = _load_word(file_path)
                doc_type = "word"
            elif ext in CODE_EXTENSIONS:
                text = _load_text(file_path)
                doc_type = "code" if ext not in {".txt", ".md"} else "text"
            else:
                continue

            if text.strip():
                documents.append({
                    "text": text,
                    "source": file_path,
                    "type": doc_type,
                    "filename": file,
                })
            else:
                logger.warning(f"Skipping empty file: {file_path}")

    logger.info(f"Loaded {len(documents)} files from {directory}")
    return documents
