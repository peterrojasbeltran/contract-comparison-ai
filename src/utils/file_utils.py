"""Utilidades de archivos para el proyecto.

Este módulo centraliza operaciones comunes sobre archivos:
- validación de existencia,
- validación de extensiones permitidas,
- lectura segura de archivos de texto.

La idea es evitar repetir lógica en main.py, agentes y parser.
"""

from __future__ import annotations

from pathlib import Path


# Extensiones soportadas por el proyecto.
# El PDF exige imágenes para el caso principal, pero también permitimos
# archivos de texto para pruebas rápidas y debugging.
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".txt", ".md"}


def validate_input_file(file_path: str | Path) -> Path:
    """Valida que el archivo exista y tenga una extensión soportada.

    Args:
        file_path: ruta del archivo a validar.

    Returns:
        Path: objeto Path ya validado.

    Raises:
        FileNotFoundError: si el archivo no existe.
        ValueError: si la extensión no está soportada.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo indicado: {path}"
        )

    if not path.is_file():
        raise ValueError(
            f"La ruta indicada no corresponde a un archivo válido: {path}"
        )

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Extensión no soportada. "
            f"Archivo recibido: {path.name}. "
            f"Extensiones válidas: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    return path


def read_text_file(file_path: str | Path) -> str:
    """Lee un archivo de texto de forma segura.

    Args:
        file_path: ruta al archivo .txt o .md

    Returns:
        str: contenido textual completo.

    Raises:
        FileNotFoundError: si el archivo no existe.
        ValueError: si no parece un archivo de texto soportado.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo de texto: {path}"
        )

    if not path.is_file():
        raise ValueError(
            f"La ruta indicada no corresponde a un archivo de texto válido: {path}"
        )

    if path.suffix.lower() not in {".txt", ".md"}:
        raise ValueError(
            f"El archivo no es de texto soportado: {path.name}"
        )

    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        # Fallback por si el archivo fue guardado con otra codificación simple.
        return path.read_text(encoding="latin-1")


def ensure_parent_dir(file_path: str | Path) -> Path:
    """Asegura que exista la carpeta padre de una ruta.

    Útil si en el futuro quieres guardar resultados, logs o salidas JSON.

    Args:
        file_path: ruta final del archivo.

    Returns:
        Path: ruta normalizada.
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path