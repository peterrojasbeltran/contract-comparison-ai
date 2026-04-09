"""Agente 2: extracción de cambios.

Este agente recibe:
- el mapa contextual generado por el Agente 1,
- el texto del contrato original,
- el texto de la adenda.

Su responsabilidad exclusiva es:
- identificar cambios,
- distinguir entre adiciones, eliminaciones y modificaciones,
- devolver un JSON listo para validarse con Pydantic.
"""

from __future__ import annotations

import json

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from models import ContractChangeOutput
from utils.file_utils import read_text_file


class ExtractionAgent:
    """Agente especializado en extraer cambios contractuales."""

    def __init__(
        self,
        model_name: str,
        api_key: str,
        max_tokens: int,
        prompt_path: str,
        langfuse_handler=None,
    ):
        """Inicializa el agente de extracción.

        Args:
            model_name: nombre del modelo OpenAI para texto.
            api_key: API key de OpenAI.
            max_tokens: máximo de tokens de salida.
            prompt_path: ruta al archivo del system prompt.
            langfuse_handler: callback opcional de Langfuse para LangChain.
        """
        # Guardamos el callback para usarlo luego en invoke().
        self.langfuse_handler = langfuse_handler

        # Cargamos el prompt desde archivo para mantener el código limpio
        # y facilitar la auditoría / defensa técnica.
        self.system_prompt = read_text_file(prompt_path)

        # Inicializamos el LLM.
        self.llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            temperature=0,
            max_tokens=max_tokens,
        )

        # Definimos el prompt.
        # OJO: si el system prompt contiene JSON de ejemplo,
        # las llaves deben estar escapadas con {{ y }}.
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.system_prompt),
                (
                    "human",
                    """
MAPA CONTEXTUAL DEL AGENTE 1:
-----------------------------
{context_map}

CONTRATO ORIGINAL:
------------------
{original_text}

ADENDA / ENMIENDA:
------------------
{amendment_text}
""",
                ),
            ]
        )

        # Encadenamos prompt + modelo.
        self.chain = self.prompt | self.llm

    def run(self, context_map: str, original_text: str, amendment_text: str) -> dict:
        """Ejecuta el agente y devuelve un diccionario validado.

        Args:
            context_map: salida textual del Agente 1.
            original_text: texto parseado del contrato original.
            amendment_text: texto parseado de la adenda.

        Returns:
            dict: resultado validado y serializable.
        """
        # Si existe handler de Langfuse, lo pasamos como callback.
        invoke_config = (
            {"callbacks": [self.langfuse_handler]}
            if self.langfuse_handler
            else None
        )

        response = self.chain.invoke(
            {
                "context_map": context_map,
                "original_text": original_text,
                "amendment_text": amendment_text,
            },
            config=invoke_config,
        )

        # Normalizamos el contenido devuelto por el modelo.
        raw_content = response.content if hasattr(response, "content") else str(response)
        cleaned = raw_content.strip()

        # Si vino en bloque markdown, lo limpiamos.
        if cleaned.startswith("```json"):
            cleaned = cleaned.removeprefix("```json").strip()
            if cleaned.endswith("```"):
                cleaned = cleaned.removesuffix("```").strip()
        elif cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```").strip()
            if cleaned.endswith("```"):
                cleaned = cleaned.removesuffix("```").strip()

        # Convertimos a dict.
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "El agente de extracción no devolvió un JSON válido. "
                f"Respuesta recibida: {raw_content}"
            ) from exc

        # Validamos inmediatamente con Pydantic.
        validated = ContractChangeOutput.model_validate(payload)

        # Devolvemos un dict limpio.
        return validated.model_dump()