from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    ENV: str = "development"
    DEBUG: bool = False
    ALLOWED_ORIGINS: List[str] = ["*"]

    # Return policy defaults (days)
    STANDARD_RETURN_WINDOW: int = 30
    ELECTRONICS_RETURN_WINDOW: int = 15
    APPAREL_RETURN_WINDOW: int = 60
    PERISHABLE_RETURN_WINDOW: int = 0   # non-returnable

    # Refund processing
    REFUND_PROCESSING_DAYS: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
