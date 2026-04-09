"""Punto de entrada principal del proyecto.

Este archivo orquesta el pipeline completo:
1. Parsing multimodal del contrato original.
2. Parsing multimodal de la adenda.
3. Ejecución del agente de contextualización.
4. Ejecución del agente de extracción.
5. Validación del resultado final con Pydantic.
6. Trazabilidad completa con Langfuse.

Versión corregida para el SDK actual de Langfuse.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from agents.contextualization_agent import ContextualizationAgent
from agents.extraction_agent import ExtractionAgent
from config import settings
from image_parser import parse_contract_image
from models import ContractChangeOutput
from services.langfuse_service import build_langfuse_clients
from utils.file_utils import validate_input_file
from utils.logger import get_logger


logger = get_logger("contract-comparison-ai")


def parse_args() -> argparse.Namespace:
    """Parsea argumentos de línea de comandos."""
    parser = argparse.ArgumentParser(
        description="Pipeline multi-agente para comparar contratos y adendas."
    )
    parser.add_argument(
        "--original",
        required=True,
        help="Ruta al contrato original (PNG/JPG/TXT).",
    )
    parser.add_argument(
        "--amendment",
        required=True,
        help="Ruta a la adenda o enmienda (PNG/JPG/TXT).",
    )
    return parser.parse_args()


def build_agents(langfuse_handler):
    """Construye ambos agentes."""
    contextualization_agent = ContextualizationAgent(
        model_name=settings.OPENAI_MODEL_TEXT,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=settings.MAX_TOKENS_AGENT_1,
        prompt_path=settings.CONTEXTUALIZATION_PROMPT_PATH,
        langfuse_handler=langfuse_handler,
    )

    extraction_agent = ExtractionAgent(
        model_name=settings.OPENAI_MODEL_TEXT,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=settings.MAX_TOKENS_AGENT_2,
        prompt_path=settings.EXTRACTION_PROMPT_PATH,
        langfuse_handler=langfuse_handler,
    )

    return contextualization_agent, extraction_agent


def main() -> None:
    """Ejecuta el pipeline completo."""
    load_dotenv()
    settings.validate()

    args = parse_args()

    original_path = validate_input_file(Path(args.original))
    amendment_path = validate_input_file(Path(args.amendment))

    langfuse_client, langfuse_handler = build_langfuse_clients()
    contextualization_agent, extraction_agent = build_agents(langfuse_handler)

    pipeline_start = time.perf_counter()

    # En el SDK actual de Langfuse para Python, la forma correcta es usar
    # start_as_current_observation(...) como context manager.
    with langfuse_client.start_as_current_observation(
        as_type="span",
        name="contract-analysis",
    ) as root_span:
        try:
            # Metadata general de la ejecución
            root_span.update(
                input={
                    "original_path": str(original_path),
                    "amendment_path": str(amendment_path),
                },
                metadata={
                    "pipeline": "contract-comparison-ai",
                    "execution_mode": "cli",
                },
            )

            # ==========================================================
            # 1) PARSING DEL CONTRATO ORIGINAL
            # ==========================================================
            logger.info("Iniciando parsing del contrato original...")
            parse_original_start = time.perf_counter()

            with langfuse_client.start_as_current_observation(
                as_type="span",
                name="parse_original_contract",
            ) as parse_original_span:
                parse_original_span.update(
                    input={"file_path": str(original_path)},
                    metadata={"stage": "vision_parsing"},
                )

                original_text = parse_contract_image(str(original_path))

                parse_original_latency_ms = round(
                    (time.perf_counter() - parse_original_start) * 1000, 2
                )

                parse_original_span.update(
                    output={
                        "preview": original_text[:1500],
                        "length": len(original_text),
                    },
                    metadata={
                        "latency_ms": parse_original_latency_ms,
                        "file_name": original_path.name,
                    },
                )

            # ==========================================================
            # 2) PARSING DE LA ADENDA
            # ==========================================================
            logger.info("Iniciando parsing de la adenda...")
            parse_amendment_start = time.perf_counter()

            with langfuse_client.start_as_current_observation(
                as_type="span",
                name="parse_amendment_contract",
            ) as parse_amendment_span:
                parse_amendment_span.update(
                    input={"file_path": str(amendment_path)},
                    metadata={"stage": "vision_parsing"},
                )

                amendment_text = parse_contract_image(str(amendment_path))

                parse_amendment_latency_ms = round(
                    (time.perf_counter() - parse_amendment_start) * 1000, 2
                )

                parse_amendment_span.update(
                    output={
                        "preview": amendment_text[:1500],
                        "length": len(amendment_text),
                    },
                    metadata={
                        "latency_ms": parse_amendment_latency_ms,
                        "file_name": amendment_path.name,
                    },
                )

            # ==========================================================
            # 3) AGENTE 1 - CONTEXTUALIZACIÓN
            # ==========================================================
            logger.info("Ejecutando ContextualizationAgent...")
            contextualization_start = time.perf_counter()

            with langfuse_client.start_as_current_observation(
                as_type="span",
                name="contextualization_agent",
            ) as contextualization_span:
                contextualization_span.update(
                    input={
                        "original_text_preview": original_text[:1200],
                        "amendment_text_preview": amendment_text[:1200],
                    },
                    metadata={"stage": "agent_contextualization"},
                )

                context_map = contextualization_agent.run(
                    original_text=original_text,
                    amendment_text=amendment_text,
                )

                contextualization_latency_ms = round(
                    (time.perf_counter() - contextualization_start) * 1000, 2
                )

                contextualization_span.update(
                    output={
                        "context_map_preview": context_map[:2000],
                        "length": len(context_map),
                    },
                    metadata={
                        "latency_ms": contextualization_latency_ms,
                    },
                )

            # ==========================================================
            # 4) AGENTE 2 - EXTRACCIÓN DE CAMBIOS
            # ==========================================================
            logger.info("Ejecutando ExtractionAgent...")
            extraction_start = time.perf_counter()

            with langfuse_client.start_as_current_observation(
                as_type="span",
                name="extraction_agent",
            ) as extraction_span:
                extraction_span.update(
                    input={
                        "context_map_preview": context_map[:1500],
                        "original_text_preview": original_text[:1000],
                        "amendment_text_preview": amendment_text[:1000],
                    },
                    metadata={"stage": "agent_extraction"},
                )

                raw_result = extraction_agent.run(
                    context_map=context_map,
                    original_text=original_text,
                    amendment_text=amendment_text,
                )

                extraction_latency_ms = round(
                    (time.perf_counter() - extraction_start) * 1000, 2
                )

                extraction_span.update(
                    output=raw_result,
                    metadata={
                        "latency_ms": extraction_latency_ms,
                    },
                )

            # ==========================================================
            # 5) VALIDACIÓN FINAL CON PYDANTIC
            # ==========================================================
            logger.info("Validando salida final con Pydantic...")
            validated_output = ContractChangeOutput.model_validate(raw_result)
            final_result = validated_output.model_dump()

            total_latency_ms = round((time.perf_counter() - pipeline_start) * 1000, 2)

            root_span.update(
                output=final_result,
                metadata={
                    "status": "success",
                    "total_latency_ms": total_latency_ms,
                },
            )

            print(json.dumps(final_result, indent=2, ensure_ascii=False))

        except Exception as exc:
            logger.exception("El pipeline falló")

            total_latency_ms = round((time.perf_counter() - pipeline_start) * 1000, 2)

            root_span.update(
                output={"error": str(exc)},
                metadata={
                    "status": "error",
                    "total_latency_ms": total_latency_ms,
                    "error_type": exc.__class__.__name__,
                },
            )
            raise

        finally:
            # Importante para scripts cortos/CLI
            try:
                langfuse_client.flush()
            except Exception:
                logger.warning("No se pudo hacer flush de Langfuse.", exc_info=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.warning("Ejecución interrumpida por el usuario.")
        sys.exit(1)