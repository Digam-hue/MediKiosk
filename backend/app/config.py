import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = "SIH26047 - MediKiosk Integration Layer"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://medikiosk:medikiosk@localhost:5433/medikiosk"
    )
    
    # LLM / Groq (Grok) API Settings
    GROK_API_KEY: str = os.getenv("GROQ_API_KEY") or os.getenv("GROK_API_KEY", "")
    GROK_API_BASE: str = os.getenv("GROQ_API_BASE") or os.getenv("GROK_API_BASE", "https://api.groq.com/openai/v1")
    GROK_MODEL: str = os.getenv("GROK_MODEL") or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    
    # JWT Auth
    SECRET_KEY: str = os.getenv("SECRET_KEY", "medikiosk_super_secret_jwt_key_2026_sih")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    
    # Storage
    STORAGE_DIR: str = os.getenv("STORAGE_DIR", "/home/user/MEDIKIOSK/storage/documents")
    
    # Embedding Model Settings
    EMBEDDING_MODEL_NAME: str = os.getenv("EMBEDDING_MODEL_NAME", "BAAI/bge-small-en-v1.5")
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")
    USE_HF_EMBEDDINGS_API: bool = os.getenv("USE_HF_EMBEDDINGS_API", "false").lower() == "true"

settings = Settings()
