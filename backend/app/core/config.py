from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


def find_env_file() -> str:
    """Find the .env file in backend/ or the project root."""
    backend_env = Path(__file__).resolve().parents[2] / ".env"
    if backend_env.exists():
        return str(backend_env)

    root_env = Path(__file__).resolve().parents[3] / ".env"
    if root_env.exists():
        return str(root_env)

    return ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # Application
    app_name: str = "ragdoc-backend"
    server_port: int = 8081
    debug: bool = False

    # PostgreSQL Database
    db_host: str = "localhost"
    db_port: int = 5434
    db_name: str = "ragdoc"
    db_user: str = "postgres"
    db_password: str = "postgres"
    database_url: str | None = None

    # Google GenAI
    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 3072

    # JWT Authentication
    jwt_secret: str = "change-this-secret-in-production-at-least-32-chars"
    jwt_expiration: int = 3600000  # milliseconds (matches Spring Boot default: 1 hour)
    jwt_algorithm: str = "HS256"

    # RAG Configuration
    rag_chunk_size: int = 700
    rag_chunk_overlap: int = 100
    rag_min_chunk_size_chars: int = 50
    rag_max_num_chunks: int = 10000
    rag_top_k: int = 5
    rag_similarity_threshold: float = 0.0
    max_upload_size_mb: int = 25
    chat_memory_limit: int = 10

    # CORS
    cors_allowed_origins: str = "*"
    cors_allowed_methods: str = "GET,POST,PUT,PATCH,DELETE,OPTIONS"
    cors_allowed_headers: str = "*"

    model_config = SettingsConfigDict(
        env_file=find_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def get_database_url(self) -> str:
        """Build the SQLAlchemy PostgreSQL connection URL."""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    def get_allowed_origins(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        origins = []
        for item in self.cors_allowed_origins.split(","):
            cleaned = item.strip()
            if cleaned:
                origins.append(cleaned)
        return origins

    def get_allowed_methods(self) -> list[str]:
        """Parse comma-separated CORS methods into a list."""
        methods = []
        for item in self.cors_allowed_methods.split(","):
            cleaned = item.strip()
            if cleaned:
                methods.append(cleaned)
        return methods

    def get_allowed_headers(self) -> list[str]:
        """Parse comma-separated CORS headers into a list."""
        headers = []
        for item in self.cors_allowed_headers.split(","):
            cleaned = item.strip()
            if cleaned:
                headers.append(cleaned)
        return headers


settings = Settings()

