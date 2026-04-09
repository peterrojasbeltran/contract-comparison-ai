"""Configuración de logging del proyecto.

Este módulo centraliza la creación de loggers para:
- evitar duplicación de configuración,
- mantener formato consistente,
- facilitar debugging y trazabilidad.

El logger se usa en:
- main.py
- servicios
- agentes (si lo necesitas)
"""

from __future__ import annotations

import logging
import sys


def get_logger(name: str = "contract-comparison-ai") -> logging.Logger:
    """Crea y retorna un logger configurado.

    Args:
        name: nombre del logger (por defecto el del proyecto).

    Returns:
        logging.Logger: instancia configurada.
    """

    logger = logging.getLogger(name)

    # Evita duplicar handlers si se llama varias veces
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    # Handler para consola (stdout)
    handler = logging.StreamHandler(sys.stdout)

    # Formato profesional para logs (ideal para defensa)
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler.setFormatter(formatter)
    logger.addHandler(handler)

    # Evita propagación a loggers padres (limpia salida)
    logger.propagate = False

    return logger