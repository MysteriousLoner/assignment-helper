from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://assignment_helper:change_me_in_production@localhost:5432/assignment_helper"

    # JWT
    jwt_secret: str = "change_me_to_a_long_random_string"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 1440

    # LLM
    default_llm_provider: str = "openai"
    default_llm_model: str = "gpt-4o"

    # Tavily
    tavily_api_key: str = ""

    # File storage
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50

    # Server
    cors_origins: str = "http://localhost:5173"

    model_config = {"env_file": "../.env", "case_sensitive": False}


settings = Settings()
