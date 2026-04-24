from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str | None = None

    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    data_dir: str = "./data"
    faiss_index_dir: str = "./data/faiss_index"
    faiss_indexes_root_dir: str = "./data/faiss_indexes"

    chunk_size: int = 2000
    chunk_overlap: int = 200

    default_top_k: int = 5

    cache_ttl_seconds: int = 120
    cache_maxsize: int = 256

    rate_limit_enabled: bool = True
    rate_limit_window_seconds: int = 60
    rate_limit_ask_max_requests: int = 30
    rate_limit_upload_max_requests: int = 10


settings = Settings()
