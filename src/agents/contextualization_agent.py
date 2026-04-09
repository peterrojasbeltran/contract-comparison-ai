"""Agente 1: contextualización.

Este agente recibe el texto del contrato original y el texto de la adenda.
Su objetivo NO es extraer cambios todavía.

Su responsabilidad es:
- entender la estructura de ambos documentos,
- identificar secciones y correspondencias,
- construir un mapa contextual útil para el siguiente agente.

El resultado puede ser texto estructurado, no necesariamente JSON.
"""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from utils.file_utils import read_text_file


class ContextualizationAgent:
    """Agente especializado en análisis comparado de estructura contractual."""

    def __init__(
        self,
        model_name: str,
        api_key: str,
        max_tokens: int,
        prompt_path: str,
        langfuse_handler=None,
    ):
        """Inicializa el agente.

        Args:
            model_name: nombre del modelo OpenAI para texto.
            api_key: API key de OpenAI.
            max_tokens: máximo de tokens de salida.
            prompt_path: ruta del archivo .txt con el system prompt.
            langfuse_handler: callback opcional de Langfuse para LangChain.
        """
        # Guardamos el callback para usarlo en invoke().
        self.langfuse_handler = langfuse_handler

        # Cargamos el system prompt desde archivo.
        # Esto facilita auditarlo, modificarlo y explicarlo en la defensa.
        self.system_prompt = read_text_file(prompt_path)

        # Inicializamos el modelo LLM que usará este agente.
        # temperature=0 para máxima consistencia y mínima creatividad.
        self.llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            temperature=0,
            max_tokens=max_tokens,
        )

        # Definimos el prompt del agente.
        # El system prompt describe el rol especializado del agente.
        # El mensaje human inyecta los dos textos parseados.
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.system_prompt),
                (
                    "human",
                    """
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

    def run(self, original_text: str, amendment_text: str) -> str:
        """Ejecuta el agente de contextualización.

        Args:
            original_text: texto extraído del contrato original.
            amendment_text: texto extraído de la adenda.

        Returns:
            str: mapa contextual generado por el agente.
        """
        # Si existe handler de Langfuse, se pasa como callback para que
        # LangChain registre la ejecución del agente en el dashboard.
        invoke_config = (
            {"callbacks": [self.langfuse_handler]}
            if self.langfuse_handler
            else None
        )

        response = self.chain.invoke(
            {
                "original_text": original_text,
                "amendment_text": amendment_text,
            },
            config=invoke_config,
        )

        # Normalizamos la salida.
        # ChatOpenAI suele devolver un objeto con atributo .content.
        content = response.content if hasattr(response, "content") else str(response)

        # Limpiamos espacios sobrantes.
        return content.strip()