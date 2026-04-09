
"""Modelos del proyecto.

Aquí definimos el contrato de datos final que el sistema debe producir.
Usamos Pydantic porque el PDF exige una salida estructurada y estrictamente validada.
"""

from typing import List

from pydantic import BaseModel, Field


class ContractChangeOutput(BaseModel):
    """Salida final validada del pipeline.

    Campos exigidos por la consigna:
    - sections_changed
    - topics_touched
    - summary_of_the_change
    """

    sections_changed: List[str] = Field(
        default_factory=list,
        description="Lista de identificadores o nombres de secciones modificadas."
    )
    topics_touched: List[str] = Field(
        default_factory=list,
        description="Lista de temas legales/comerciales afectados por la adenda."
    )
    summary_of_the_change: str = Field(
        ...,
        description="Resumen detallado, claro y preciso de los cambios detectados."
    )
