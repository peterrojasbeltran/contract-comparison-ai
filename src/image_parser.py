"""Módulo de parsing multimodal de contratos.

Este archivo implementa la función principal parse_contract_image(), que:
- recibe la ruta de un archivo,
- detecta si es imagen o texto,
- si es imagen la convierte a base64 y la envía a OpenAI GPT-4o Vision,
- si es texto lo lee directamente (útil para debugging y pruebas rápidas).

Aunque el caso evaluado principal del PDF son imágenes, soportar .txt ayuda
mucho para pruebas locales y para aislar problemas del pipeline.
"""

from __future__ import annotations

import base64
import mimetypes
from pathlib import Path

from openai import OpenAI

from config import settings
from utils.file_utils import read_text_file


def _is_text_file(file_path: Path) -> bool:
    """Determina si el archivo es de texto plano."""
    return file_path.suffix.lower() in {".txt", ".md"}


def _is_supported_image(file_path: Path) -> bool:
    """Determina si el archivo es una imagen soportada."""
    return file_path.suffix.lower() in {".png", ".jpg", ".jpeg"}


def _encode_image_to_base64(file_path: Path) -> str:
    """Convierte una imagen local a base64.

    Args:
        file_path: ruta de la imagen.

    Returns:
        str: contenido base64 de la imagen.
    """
    with open(file_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def _guess_mime_type(file_path: Path) -> str:
    """Detecta el MIME type de la imagen.

    Si no puede detectarlo, usa image/png por defecto.
    """
    mime_type, _ = mimetypes.guess_type(str(file_path))
    return mime_type or "image/png"


def parse_contract_image(file_path: str) -> str:
    """Parsea un contrato desde imagen o texto.

    Comportamiento:
    - Si el archivo es .txt/.md, se lee directo.
    - Si es .png/.jpg/.jpeg, se envía a GPT-4o Vision.
    - Si no es soportado, lanza error.

    Args:
        file_path: ruta al archivo de entrada.

    Returns:
        str: texto extraído del documento.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {file_path}")

    # ==========================================================
    # MODO TEXTO
    # ==========================================================
    # Esto no reemplaza el caso real de visión, pero es útil para:
    # - debugging
    # - pruebas rápidas
    # - aislar problemas del pipeline
    if _is_text_file(path):
        return read_text_file(str(path)).strip()

    # ==========================================================
    # MODO IMAGEN
    # ==========================================================
    if not _is_supported_image(path):
        raise ValueError(
            "Formato no soportado. Usa PNG, JPG, JPEG o TXT. "
            f"Archivo recibido: {path.name}"
        )

    if not settings.OPENAI_API_KEY:
        raise EnvironmentError(
            "Falta OPENAI_API_KEY en el entorno. Revisa tu archivo .env"
        )

    # Inicializamos cliente OpenAI
    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    # Convertimos imagen a base64
    base64_image = _encode_image_to_base64(path)
    mime_type = _guess_mime_type(path)

    # Prompt de parsing multimodal.
    # Está diseñado para maximizar fidelidad y respetar estructura.
    system_prompt = (
        "Eres un asistente experto en extracción fiel de texto desde contratos escaneados. "
        "Tu única tarea es leer el documento y transcribir su contenido de la forma más precisa posible. "
        "Debes respetar al máximo la estructura del documento, incluyendo títulos, secciones, numeración, "
        "cláusulas, subtítulos, listas y saltos de línea relevantes. "
        "No resumas, no expliques, no traduzcas y no inventes información. "
        "Si hay texto ilegible, indícalo entre corchetes como [texto ilegible]. "
        "Devuelve únicamente el texto extraído."
    )

    user_prompt = (
        "Extrae el texto completo del contrato de manera fiel. "
        "Respeta la jerarquía del documento (secciones, cláusulas, subtítulos y numeración). "
        "No hagas resumen. No omitas contenido visible."
    )

    # Llamada a OpenAI multimodal
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL_VISION,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{base64_image}"
                        },
                    },
                ],
            },
        ],
        temperature=0,
        max_tokens=settings.MAX_TOKENS_VISION,
    )

    # Extraemos contenido textual de la respuesta
    extracted_text = response.choices[0].message.content

    if not extracted_text or not extracted_text.strip():
        raise ValueError(
            f"OpenAI no devolvió texto para el archivo: {path.name}"
        )

    return extracted_text.strip()