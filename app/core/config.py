from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    anthropic_api_key: str
    claude_model: str = "claude-sonnet-4-6"

    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str
    mysql_password: str
    mysql_database: str

    chroma_persist_dir: str = "./chroma_db"
    chroma_collection_name: str = "rag_collection"

    project_data_dir: str = "./data/project"

    top_k_results: int = 5
    db_fetch_limit: int = 100

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
