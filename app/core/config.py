from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    KAIROVA_NAME: str = "KAIROVA"
    KAIROVA_VERSION: str = "0.1.0"
    KAIROVA_ENV: str = "development"

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    OLLAMA_BASE_URL: str = "http://172.17.0.1:11434"
    OLLAMA_DEFAULT_MODEL: str = "qwen3.5:4b"

    DATABASE_PATH: str = "/data/kairova/storage/kairova.db"

    CONTEXT_MAX_CHARS: int = 8000

    MEMORY_MAX_CHARS: int = 2000

    BACKUP_DIR: str = "/data/kairova/backups/db"
    BACKUP_KEEP: int = 14

    BACKUP_INTERVAL_HOURS: int = 24  # 0 turns automatic backups off

    GOOGLE_CONFIG_DIR: str = "/data/kairova/config"

    AUTH_ENABLED: bool = True
    AUTH_FILE: str = "/data/kairova/config/auth.json"
    SESSION_HOURS: int = 24

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
