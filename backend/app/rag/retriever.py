from typing import List

from langchain_core.documents import Document

from app.config import Settings
from app.rag.embeddings import EmbeddingPipeline

# Targeted queries covering the main OWASP / CWE categories.
# Multiple narrow queries outperform a single broad query for security retrieval.
SECURITY_QUERIES = [
    "authentication authorization password token secret key credential",
    "SQL query database user input raw string format",
    "eval exec subprocess shell os.system command injection",
    "pickle deserialize yaml.load unsafe marshal",
    "cryptography hash md5 sha1 random seed weak",
    "environment variable config secret hardcoded API key",
    "HTTP request URL redirect open external input",
    "file path traversal read write open directory",
]


class AuditRetriever:
    def __init__(self, settings: Settings, embedding_pipeline: EmbeddingPipeline) -> None:
        self.settings = settings
        self.embedding_pipeline = embedding_pipeline

    def retrieve(self, query: str, collection_name: str, k: int = 8) -> List[Document]:
        vs = self.embedding_pipeline.get_vectorstore(collection_name)
        return vs.similarity_search(query, k=k)

    def retrieve_security_relevant(
        self, collection_name: str, k_per_query: int = 5
    ) -> List[Document]:
        """Run all security-category queries and return deduplicated results."""
        seen_sources: set[str] = set()
        results: List[Document] = []

        for query in SECURITY_QUERIES:
            docs = self.retrieve(query, collection_name, k=k_per_query)
            for doc in docs:
                source = doc.metadata.get("source", "")
                # Deduplicate by (source, page_content hash) to avoid near-duplicates
                key = f"{source}:{hash(doc.page_content)}"
                if key not in seen_sources:
                    seen_sources.add(key)
                    results.append(doc)

        return results
