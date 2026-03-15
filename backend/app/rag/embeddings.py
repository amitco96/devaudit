from typing import List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from app.config import Settings

EMBED_BATCH_SIZE = 100


class EmbeddingPipeline:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._embeddings = OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )

    def _get_vectorstore(self, collection_name: str) -> Chroma:
        return Chroma(
            collection_name=collection_name,
            embedding_function=self._embeddings,
            persist_directory=self.settings.chroma_persist_dir,
        )

    def collection_exists(self, collection_name: str) -> bool:
        """Return True if the collection already has documents."""
        try:
            vs = self._get_vectorstore(collection_name)
            return vs._collection.count() > 0
        except Exception:
            return False

    def embed_and_store(self, documents: List[Document], collection_name: str) -> Chroma:
        """Embed documents in batches and persist to Chroma."""
        vs = self._get_vectorstore(collection_name)
        for i in range(0, len(documents), EMBED_BATCH_SIZE):
            batch = documents[i : i + EMBED_BATCH_SIZE]
            vs.add_documents(batch)
        return vs

    def get_vectorstore(self, collection_name: str) -> Chroma:
        """Load an existing collection for retrieval."""
        return self._get_vectorstore(collection_name)
