from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(ROOT / ".env", ROOT.parent / ".env"), extra="ignore")
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    llm_timeout: float = 30
    embedding_provider: str = "tfidf"
    embedding_base_url: str = ""
    embedding_api_key: str = ""
    embedding_model: str = ""
    github_username: str = "YASHIKAA25"
    frontend_origins: str = "http://localhost:8000,http://127.0.0.1:8000"
    frontend_dir: str = str(ROOT / "frontend")
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""
    web3forms_access_key: str = ""
    contact_to: str = "yashikaa2405@gmail.com"
    assistant_rate_per_min: int = 10
    contact_rate_per_hour: int = 3
