"""Environment-backed configuration for MathMind and its Azure services."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    app_env: str
    azure_ai_endpoint: str
    azure_ai_api_key: str
    azure_ai_model_deployment: str
    azure_ai_api_version: str
    document_intelligence_endpoint: str
    document_intelligence_key: str
    key_vault_url: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_env=os.getenv("APP_ENV", "development"),
            azure_ai_endpoint=os.getenv("AZURE_AI_ENDPOINT", "").strip(),
            azure_ai_api_key=os.getenv("AZURE_AI_API_KEY", "").strip(),
            azure_ai_model_deployment=os.getenv("AZURE_AI_MODEL_DEPLOYMENT", "").strip(),
            azure_ai_api_version=os.getenv("AZURE_AI_API_VERSION", "2024-10-21").strip(),
            document_intelligence_endpoint=os.getenv(
                "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", ""
            ).strip(),
            document_intelligence_key=os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", "").strip(),
            key_vault_url=os.getenv("AZURE_KEY_VAULT_URL", "").strip(),
        )

    @property
    def live_ai_ready(self) -> bool:
        return all(
            (
                self.azure_ai_endpoint,
                self.azure_ai_api_key,
                self.azure_ai_model_deployment,
            )
        )

    @property
    def document_intelligence_ready(self) -> bool:
        return bool(self.document_intelligence_endpoint and self.document_intelligence_key)

    def missing_live_settings(self) -> list[str]:
        required = {
            "AZURE_AI_ENDPOINT": self.azure_ai_endpoint,
            "AZURE_AI_API_KEY": self.azure_ai_api_key,
            "AZURE_AI_MODEL_DEPLOYMENT": self.azure_ai_model_deployment,
        }
        return [name for name, value in required.items() if not value]


settings = Settings.from_env()
