import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = "PDE Tool"
    PROJECT_VERSION: str = "1.0.0"

    # API settings
    API_PREFIX: str = "/api"

    # LLM settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "your_openai_api_key")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")

    # Vector DB settings (example for Qdrant)
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    EZBASE_INDEX_NAME: str = os.getenv("EZBASE_INDEX_NAME", "ezbase-attributes")
    WEBSITE_INDEX_NAME: str = os.getenv("WEBSITE_INDEX_NAME", "website-attributes")

    # MongoDB settings
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://admin:password@localhost:27017/pde_tool?authSource=admin")
    MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "pde_tool")
    MONGODB_USERNAME: str = os.getenv("MONGODB_USERNAME", "admin")
    MONGODB_PASSWORD: str = os.getenv("MONGODB_PASSWORD", "password")

    # Scraping settings
    SCRAPING_TIMEOUT: int = int(os.getenv("SCRAPING_TIMEOUT", 30)) # seconds

    # Concurrency settings
    MAX_WORKERS: int = int(os.getenv("MAX_WORKERS", 5))

settings = Settings()
