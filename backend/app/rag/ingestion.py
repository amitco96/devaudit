import shutil
import tempfile
from pathlib import Path
from typing import List

from git import Repo
from langchain_community.document_loaders.generic import GenericLoader
from langchain_community.document_loaders.parsers import LanguageParser
from langchain_core.documents import Document
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter

from app.config import Settings

# File extensions to load — source code + config + docs
INCLUDED_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".java", ".go", ".rs", ".rb", ".php",
    ".yaml", ".yml", ".json", ".toml",
    ".md", ".txt", ".sh", ".bash",
    ".tf", ".hcl",
}

# Directories to skip entirely
EXCLUDED_DIRS = {
    "node_modules", ".git", "__pycache__", "dist",
    "build", ".venv", "venv", "env", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", "coverage",
}

# Map file extension → LangChain Language enum for code-aware splitting
EXTENSION_TO_LANGUAGE: dict[str, Language] = {
    ".py": Language.PYTHON,
    ".js": Language.JS,
    ".jsx": Language.JS,
    ".ts": Language.JS,
    ".tsx": Language.JS,
    ".go": Language.GO,
    ".rs": Language.RUST,
    ".rb": Language.RUBY,
    ".java": Language.JAVA,
}


def _slugify_url(url: str) -> str:
    """Convert a GitHub URL to a safe collection name: github_com_owner_repo."""
    return (
        url.replace("https://", "")
        .replace("http://", "")
        .replace("/", "_")
        .replace(".", "_")
        .replace("-", "_")
        .lower()
        .strip("_")
    )


class RepoIngester:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def clone_repo(self, repo_url: str, target_dir: Path) -> Path:
        url = repo_url
        if self.settings.github_token:
            url = url.replace("https://", f"https://{self.settings.github_token}@")
        Repo.clone_from(url, str(target_dir))
        return target_dir

    def load_documents(self, repo_path: Path, repo_url: str, repo_id: str) -> List[Document]:
        documents: List[Document] = []

        for file_path in repo_path.rglob("*"):
            # Skip excluded directories
            if any(excl in file_path.parts for excl in EXCLUDED_DIRS):
                continue
            if not file_path.is_file():
                continue
            if file_path.suffix not in INCLUDED_EXTENSIONS:
                continue
            # Skip very large files (>500 KB) — likely generated/binary-adjacent
            if file_path.stat().st_size > 500_000:
                continue

            try:
                loader = GenericLoader.from_filesystem(
                    str(file_path.parent),
                    glob=file_path.name,
                    suffixes=[file_path.suffix],
                    parser=LanguageParser(language=None, parser_threshold=0),
                )
                docs = loader.load()
                for doc in docs:
                    doc.metadata["repo_url"] = repo_url
                    doc.metadata["repo_id"] = repo_id
                    doc.metadata["language"] = file_path.suffix.lstrip(".")
                documents.extend(docs)
            except Exception:
                # Skip unparseable files silently; log if needed
                pass

        return documents

    def split_documents(self, documents: List[Document]) -> List[Document]:
        chunks: List[Document] = []

        # Group docs by language for language-aware splitting
        by_language: dict[str | None, List[Document]] = {}
        for doc in documents:
            ext = "." + doc.metadata.get("language", "")
            lang = EXTENSION_TO_LANGUAGE.get(ext)
            by_language.setdefault(lang, []).append(doc)

        for lang, docs in by_language.items():
            if lang is not None:
                splitter = RecursiveCharacterTextSplitter.from_language(
                    language=lang,
                    chunk_size=1500,
                    chunk_overlap=200,
                )
            else:
                splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1500,
                    chunk_overlap=200,
                )
            chunks.extend(splitter.split_documents(docs))

        return chunks

    def ingest(self, repo_url: str) -> tuple[List[Document], str]:
        """Clone repo, load files, split into chunks. Returns (chunks, repo_id)."""
        repo_id = _slugify_url(repo_url)
        tmp_dir = Path(tempfile.mkdtemp())

        try:
            repo_path = self.clone_repo(repo_url, tmp_dir)
            documents = self.load_documents(repo_path, repo_url, repo_id)
            chunks = self.split_documents(documents)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

        return chunks, repo_id
