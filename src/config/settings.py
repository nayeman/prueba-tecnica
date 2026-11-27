"""Configuración de rutas y variables de entorno (.env)."""

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DATOS_DIR = DATA_DIR
ASSETS_DIR = BASE_DIR / "assets"
OUTPUT_DIR = BASE_DIR / "output"

ASSETS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MODELO_PATH = OUTPUT_DIR / "modelo_coeficientes.json"
BACKTEST_PATH = OUTPUT_DIR / "metricas_backtest.json"
FORECAST_PATH = OUTPUT_DIR / "forecast.csv"

load_dotenv(BASE_DIR / ".env", override=False)


class Settings(BaseSettings):
    """Secretos y parámetros cargados desde .env o entorno Azure."""

    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    azure_openai_endpoint: str = Field(default="", alias="AZURE_OPENAI_ENDPOINT")
    azure_openai_api_version: str = Field(default="2024-12-01-preview", alias="AZURE_OPENAI_API_VERSION")
    azure_client_id: str = Field(default="", alias="AZURE_CLIENT_ID")
    llm_model_id: str = Field(default="google_genai:gemini-2.5-flash", alias="LLM_MODEL_ID")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    model_config = {"populate_by_name": True}

    def validate_llm_key(self) -> None:
        """Valida la configuración requerida según el proveedor LLM activo."""
        provider = self.llm_model_id.split(":")[0]
        if provider == "google_genai" and not self.google_api_key:
            raise ValueError("Falta GOOGLE_API_KEY en .env")
        if provider == "openai" and not self.openai_api_key:
            raise ValueError("Falta OPENAI_API_KEY en .env")
        if provider == "azure_openai" and not self.azure_openai_endpoint:
            raise ValueError("Falta AZURE_OPENAI_ENDPOINT para usar Azure OpenAI")

    def apply_to_env(self) -> None:
        """Exporta las claves al entorno para que LangChain las detecte."""
        if self.google_api_key:
            os.environ["GOOGLE_API_KEY"] = self.google_api_key
        if self.openai_api_key:
            os.environ["OPENAI_API_KEY"] = self.openai_api_key


settings = Settings()
settings.apply_to_env()
