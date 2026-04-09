"""Configuración central del proyecto.

Este módulo centraliza:
- variables de entorno,
- rutas importantes,
- nombres de modelos,
- parámetros generales del pipeline.

La idea es evitar valores hardcodeados repartidos por todo el proyecto.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


# Cargamos variables de entorno desde .env
load_dotenv()


@dataclass
class Settings:
    """Clase de configuración central del proyecto."""

    # ==========================================================
    # PATHS BASE
    # ==========================================================
    # Detectamos la raíz del proyecto tomando como referencia este archivo:
    # src/config.py -> parent = src -> parent.parent = raíz del proyecto
    PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

    # Carpeta principal de prompts
    PROMPTS_DIR: Path = PROJECT_ROOT / "src" / "prompts"

    # Rutas específicas de prompts
    CONTEXTUALIZATION_PROMPT_PATH: str = str(
        PROMPTS_DIR / "contextualization_prompt.txt"
    )
    EXTRACTION_PROMPT_PATH: str = str(
        PROMPTS_DIR / "extraction_prompt.txt"
    )

    # ==========================================================
    # OPENAI
    # ==========================================================
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # Modelo para parsing multimodal de imágenes
    OPENAI_MODEL_VISION: str = os.getenv("OPENAI_MODEL_VISION", "gpt-4o")

    # Modelo para agentes de texto
    OPENAI_MODEL_TEXT: str = os.getenv("OPENAI_MODEL_TEXT", "gpt-4o-mini")

    # ==========================================================
    # LANGFUSE
    # ==========================================================
    LANGFUSE_PUBLIC_KEY: str = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    LANGFUSE_SECRET_KEY: str = os.getenv("LANGFUSE_SECRET_KEY", "")
    LANGFUSE_BASE_URL: str = os.getenv(
        "LANGFUSE_BASE_URL",
        "https://cloud.langfuse.com",
    )

    # ==========================================================
    # TOKENS Y PARÁMETROS DEL PIPELINE
    # ==========================================================
    # Máximo de tokens para el parsing multimodal.
    MAX_TOKENS_VISION: int = int(os.getenv("MAX_TOKENS_VISION", "4000"))

    # Máximo de tokens para el Agente 1 (contextualización)
    MAX_TOKENS_AGENT_1: int = int(os.getenv("MAX_TOKENS_AGENT_1", "2500"))

    # Máximo de tokens para el Agente 2 (extracción)
    MAX_TOKENS_AGENT_2: int = int(os.getenv("MAX_TOKENS_AGENT_2", "2500"))

    # Tiempo de timeout opcional para futuras extensiones
    REQUEST_TIMEOUT_SECONDS: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "90"))

    def validate(self) -> None:
        """Valida configuración mínima requerida.

        Lanza errores claros para facilitar debugging y defensa técnica.
        """
        missing = []

        if not self.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY")

        if missing:
            raise EnvironmentError(
                "Faltan variables de entorno requeridas: "
                + ", ".join(missing)
                + ". Revisa tu archivo .env"
            )

        # Validamos que existan los prompts
        if not Path(self.CONTEXTUALIZATION_PROMPT_PATH).exists():
            raise FileNotFoundError(
                f"No se encontró el prompt de contextualización en: "
                f"{self.CONTEXTUALIZATION_PROMPT_PATH}"
            )

        if not Path(self.EXTRACTION_PROMPT_PATH).exists():
            raise FileNotFoundError(
                f"No se encontró el prompt de extracción en: "
                f"{self.EXTRACTION_PROMPT_PATH}"
            )


# Instancia única para importar desde cualquier módulo
settings = Settings()