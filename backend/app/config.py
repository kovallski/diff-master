from typing import List
from pydantic_settings import BaseSettings
from pydantic import AnyHttpUrl
import os
from pathlib import Path
from dotenv import load_dotenv

# Explicitly load .env file before creating Settings
# Try multiple possible locations
env_paths = [
    Path(__file__).parent.parent / ".env",  # backend/.env
    Path(__file__).parent.parent.parent / ".env",  # project root/.env
    Path.cwd() / ".env",  # current working directory
]

loaded = False
for env_path in env_paths:
    env_path_resolved = Path(env_path).resolve()
    if env_path_resolved.exists():
        env_path_str = str(env_path_resolved)
        print(f"[Config] Found .env at: {env_path_str}")
        
        # Try loading with explicit encoding
        try:
            # Read file manually and parse
            loaded_vars = []
            with open(env_path_str, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"[Config] File size: {len(content)} bytes")
                print(f"[Config] First 200 chars: {content[:200]}")
                
                for line_num, line in enumerate(content.splitlines(), 1):
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        os.environ[key] = value
                        loaded_vars.append(key)
                        if key in ['DATABASE_URL', 'SECRET_KEY', 'CELERY_BROKER_URL']:
                            print(f"[Config] Loaded {key} = {value[:50]}...")
            
            loaded = True
            print(f"[Config] ✓ Manually loaded {len(loaded_vars)} variables from: {env_path_str}")
        except Exception as e:
            print(f"[Config] Error reading .env: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to load_dotenv
            result = load_dotenv(dotenv_path=env_path_str, override=True, encoding='utf-8')
            loaded = True
            print(f"[Config] load_dotenv result: {result}")
        
        # Verify variables are loaded
        db_url = os.getenv("DATABASE_URL")
        secret_key = os.getenv("SECRET_KEY")
        celery_broker = os.getenv("CELERY_BROKER_URL")
        print(f"[Config] After loading - DATABASE_URL in os.environ: {bool(db_url)}")
        print(f"[Config] After loading - SECRET_KEY in os.environ: {bool(secret_key)}")
        print(f"[Config] After loading - CELERY_BROKER_URL in os.environ: {bool(celery_broker)}")
        if db_url:
            print(f"[Config] DATABASE_URL value: {db_url[:60]}...")
        break

if not loaded:
    print(f"[Config] ✗ WARNING: .env file not found in any of these locations:")
    for env_path in env_paths:
        resolved = Path(env_path).resolve()
        exists = "✓" if resolved.exists() else "✗"
        print(f"  {exists} {resolved}")


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Legal Diff"
    APP_VERSION: str = "1.0.0"
    
    # Database
    DATABASE_URL: str
    
    # Redis & Celery
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str
    
    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # LLM
    OPENAI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    LLM_MODEL: str = "deepseek-chat"  # or gpt-4-turbo-preview for OpenAI
    
    # Email
    SMTP_HOST: str = "smtp.example.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@example.com"
    SMTP_FROM_NAME: str = "Legal Diff"
    
    # CORS
    # Include common local dev origins to avoid login issues due to CORS
    BACKEND_CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"
    
    # Authentication
    DISABLE_AUTH: bool = False
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",")]
    
    model_config = {
        "env_file": [
            str(Path(__file__).parent.parent / ".env"),  # backend/.env
            str(Path(__file__).parent.parent.parent / ".env"),  # project root/.env
            ".env"  # current directory
        ],
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        # Read from environment variables (os.environ) which are loaded by load_dotenv
        "env_ignore_empty": False,
        "extra": "ignore",  # Ignore extra fields from .env that are not in Settings
    }


settings = Settings()

