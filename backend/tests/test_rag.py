"""Tests for the RAG pipeline (ingestion + retriever)."""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.documents import Document
from langchain_text_splitters import Language

from app.rag.ingestion import RepoIngester, _slugify_url


class TestSlugifyUrl:
    def test_basic_github_url(self):
        result = _slugify_url("https://github.com/owner/repo")
        assert result == "github_com_owner_repo"

    def test_strips_trailing_slash(self):
        result = _slugify_url("https://github.com/owner/repo/")
        assert "github_com_owner_repo" in result

    def test_no_special_chars(self):
        result = _slugify_url("https://github.com/my-org/my-repo")
        assert all(c.isalnum() or c == "_" for c in result)


class TestRepoIngester:
    def test_split_documents_python(self, mock_settings, sample_documents):
        ingester = RepoIngester(mock_settings)
        # Assign python language metadata
        for doc in sample_documents:
            doc.metadata["language"] = "py"

        chunks = ingester.split_documents(sample_documents)
        assert isinstance(chunks, list)
        assert len(chunks) >= len(sample_documents)
        for chunk in chunks:
            assert isinstance(chunk, Document)
            assert len(chunk.page_content) <= 1600  # chunk_size + some tolerance

    def test_split_documents_unknown_extension(self, mock_settings):
        ingester = RepoIngester(mock_settings)
        docs = [
            Document(
                page_content="Some text content " * 200,
                metadata={"source": "README.md", "language": "md"},
            )
        ]
        chunks = ingester.split_documents(docs)
        assert len(chunks) >= 1

    def test_split_preserves_metadata(self, mock_settings, sample_documents):
        ingester = RepoIngester(mock_settings)
        for doc in sample_documents:
            doc.metadata["language"] = "py"
            doc.metadata["repo_id"] = "test_repo"

        chunks = ingester.split_documents(sample_documents)
        for chunk in chunks:
            assert "repo_id" in chunk.metadata

    def test_load_documents_filters_excluded_dirs(self, mock_settings, tmp_path):
        ingester = RepoIngester(mock_settings)

        # Create a legitimate file and one in an excluded dir
        (tmp_path / "main.py").write_text("print('hello')")
        node_modules = tmp_path / "node_modules"
        node_modules.mkdir()
        (node_modules / "index.js").write_text("module.exports = {}")

        docs = ingester.load_documents(tmp_path, "https://github.com/x/y", "x_y")
        sources = [d.metadata.get("source", "") for d in docs]
        assert not any("node_modules" in s for s in sources)

    def test_load_documents_skips_large_files(self, mock_settings, tmp_path):
        ingester = RepoIngester(mock_settings)
        large_file = tmp_path / "big.py"
        large_file.write_bytes(b"x" * 600_000)  # > 500 KB

        docs = ingester.load_documents(tmp_path, "https://github.com/x/y", "x_y")
        sources = [d.metadata.get("source", "") for d in docs]
        assert not any("big.py" in s for s in sources)

    @patch("app.rag.ingestion.Repo")
    @patch("app.rag.ingestion.tempfile.mkdtemp")
    @patch("app.rag.ingestion.shutil.rmtree")
    def test_ingest_cleans_up_temp_dir(
        self, mock_rmtree, mock_mkdtemp, mock_repo_cls, mock_settings, tmp_path
    ):
        mock_mkdtemp.return_value = str(tmp_path)
        mock_repo_cls.clone_from = MagicMock()

        # Create a small file so load_documents has something to process
        (tmp_path / "app.py").write_text("x = 1")

        ingester = RepoIngester(mock_settings)
        chunks, repo_id = ingester.ingest("https://github.com/owner/repo")

        mock_rmtree.assert_called_once()
        assert repo_id == "github_com_owner_repo"
