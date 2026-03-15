from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # LLM provider selection
    llm_provider: str = "openai"  # "openai" | "anthropic"

    # API keys — no defaults; startup fails clearly if missing
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Model names
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    # Local Chroma vector store
    chroma_persist_dir: str = "./chroma_db"

    # GitHub (optional for public repos)
    github_token: str = ""

    # LangSmith tracing
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "devaudit"

    # Logging
    log_level: str = "INFO"

    def validate_llm_keys(self) -> None:
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is required when LLM_PROVIDER=openai. "
                "Copy backend/.env.example to backend/.env and set your key."
            )
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic. "
                "Copy backend/.env.example to backend/.env and set your key."
            )
        # Embeddings always use OpenAI (Anthropic has no embeddings API)
        if not self.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is always required for embeddings (Anthropic has no embeddings API)."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
