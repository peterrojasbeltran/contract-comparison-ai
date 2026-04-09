
"""Servicio que encapsula las llamadas a OpenAI.

Separar esta lógica ayuda a:
- tener el código más limpio,
- centralizar manejo de errores,
- facilitar explicaciones en la defensa.
"""

from __future__ import annotations

from typing import Any

from openai import OpenAI


class OpenAIService:
    """Pequeño wrapper alrededor del cliente oficial de OpenAI."""

    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY no está configurada. "
                "Debes agregarla en el archivo .env."
            )

        self.client = OpenAI(api_key=api_key)

    def extract_text_from_image(
        self,
        *,
        base64_image: str,
        mime_type: str,
        model: str,
        max_tokens: int,
        prompt: str,
    ) -> tuple[str, Any]:
        """Envía una imagen al modelo multimodal y devuelve el texto extraído.

        Returns
        -------
        tuple[str, Any]
            Texto extraído y objeto respuesta crudo.
        """
        try:
            response = self.client.responses.create(
                model=model,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "input_text",
                                "text": prompt,
                            },
                            {
                                "type": "input_image",
                                "image_url": f"data:{mime_type};base64,{base64_image}",
                            },
                        ],
                    }
                ],
                max_output_tokens=max_tokens,
            )
        except Exception as exc:
            raise RuntimeError(f"Error al llamar a OpenAI Vision: {exc}") from exc

        text_output = getattr(response, "output_text", None)

        if not text_output:
            # Fallback defensivo por si cambia la forma de salida.
            try:
                pieces = []
                for item in response.output:
                    for content in item.content:
                        if getattr(content, "type", "") == "output_text":
                            pieces.append(content.text)
                text_output = "\n".join(pieces).strip()
            except Exception as exc:
                raise RuntimeError(
                    "La respuesta de OpenAI no contiene texto parseable."
                ) from exc

        return text_output.strip(), response
