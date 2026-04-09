"""Servicio de inicialización de Langfuse.

Este módulo centraliza la configuración de Langfuse para:
1. Crear el cliente principal del SDK.
2. Crear el callback handler para LangChain.
3. Validar que existan las credenciales necesarias.
4. Permitir que el resto del proyecto no dependa de detalles de configuración.

La idea es que main.py solo llame:
    langfuse_client, langfuse_handler = build_langfuse_clients()
"""

from __future__ import annotations

import os

from langfuse import get_client
from langfuse.langchain import CallbackHandler


def build_langfuse_clients():
    """Construye y devuelve el cliente principal de Langfuse y su callback handler.

    Returns:
        tuple:
            - langfuse_client: cliente principal del SDK de Langfuse
            - langfuse_handler: callback para integrar Langfuse con LangChain

    Raises:
        EnvironmentError:
            Si faltan variables necesarias para conectar Langfuse.
    """

    # Leemos variables de entorno.
    # Si alguna falta, levantamos error claro para que sea fácil de explicar
    # en defensa y fácil de debuggear.
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")
    base_url = os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com")

    missing = []
    if not public_key:
        missing.append("LANGFUSE_PUBLIC_KEY")
    if not secret_key:
        missing.append("LANGFUSE_SECRET_KEY")

    if missing:
        raise EnvironmentError(
            "Faltan variables de entorno de Langfuse: "
            + ", ".join(missing)
            + ". Revisa tu archivo .env"
        )

    # Aseguramos que el SDK pueda leer estas variables.
    # Aunque get_client() suele leerlas directamente del entorno,
    # las dejamos explícitas para evitar comportamientos ambiguos.
    os.environ["LANGFUSE_PUBLIC_KEY"] = public_key
    os.environ["LANGFUSE_SECRET_KEY"] = secret_key
    os.environ["LANGFUSE_BASE_URL"] = base_url

    # Cliente principal del SDK.
    # Este cliente permite crear trazas, spans y hacer flush().
    langfuse_client = get_client()

    # Callback handler para LangChain.
    # Esto permite que chain.invoke(..., config={"callbacks": [handler]})
    # envíe información al dashboard de Langfuse.
    langfuse_handler = CallbackHandler()

    return langfuse_client, langfuse_handler