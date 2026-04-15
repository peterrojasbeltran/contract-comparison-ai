# 🧠 Contract Comparison AI

Sistema multi-agente basado en IA para comparar contratos legales y sus adendas, detectando cambios de forma automática.

---

# 🎯 Problema

La comparación manual de contratos y adendas es:
- lenta
- propensa a errores
- difícil de escalar

Este sistema automatiza el proceso usando IA, permitiendo:
- detectar cambios rápidamente
- mejorar precisión
- generar salidas estructuradas listas para análisis

---

# 🏗️ Arquitectura del sistema

## 🔷 Flujo general

        ┌──────────────┐
        │  Imagen (PNG)│
        │  Contrato    │
        └──────┬───────┘
               │
               ▼
      ┌──────────────────────────────┐
      │ GPT-4o Vision (OpenAI)       │
      │ Parsing multimodal           │
      └────────┬─────────────────────┘
               │
               ▼
      ┌──────────────────────────────┐
      │ LangChain                    │
      │ Agente 1: Contextualización │
      └────────┬─────────────────────┘
               │
               ▼
      ┌──────────────────────────────┐
      │ LangChain                    │
      │ Agente 2: Extracción         │
      └────────┬─────────────────────┘
               │
               ▼
      ┌──────────────────────────────┐
      │ Pydantic                     │
      │ Validación de salida         │
      └────────┬─────────────────────┘
               │
               ▼
      ┌──────────────────────────────┐
      │ JSON Final                   │
      └────────┬─────────────────────┘
               │
               ▼
      ┌──────────────────────────────┐
      │ Langfuse                     │
      │ Observabilidad / trazas      │
      └──────────────────────────────┘

---

# 🤖 Agentes

## 🧠 Agente 1: ContextualizationAgent
- analiza estructura del contrato
- identifica secciones
- mapea correspondencias entre documentos
- NO detecta cambios

## ⚖️ Agente 2: ExtractionAgent
- recibe contexto + textos
- detecta:
  - adiciones
  - eliminaciones
  - modificaciones
- devuelve JSON estructurado

---

# 🧱 Validación

Se utiliza Pydantic para validar la salida:

class ContractChangeOutput(BaseModel):
    sections_changed: List[str]
    topics_touched: List[str]
    summary_of_the_change: str

---

# 📊 Trazabilidad (Langfuse)

Se registran los siguientes spans:

- contract-analysis
  - parse_original_contract
  - parse_amendment_contract
  - contextualization_agent
  - extraction_agent

Cada span incluye:
- inputs
- outputs
- latencia
- metadata

## Ejemplo de ejecución en Langfuse

A continuación se muestra una traza real del pipeline:

![Langfuse Trace](docs/langfuse_trace.png)

> Nota: La ejecución completa puede visualizarse en Langfuse (requiere acceso):
> https://us.cloud.langfuse.com/project/cmnr4vwg50hx0ad07e0p9qjba/traces

---

# 🧰 Stack Tecnológico

## 🐍 Python
Lenguaje principal del proyecto.

Se utiliza para:
- orquestar todo el pipeline
- integrar servicios (OpenAI, Langfuse)
- estructurar el sistema en módulos (agentes, parser, servicios)

---

## 🤖 OpenAI GPT-4o (Vision + Texto)

### 🔹 GPT-4o Vision
Se utiliza para el parsing multimodal:
- recibe imágenes de contratos (PNG/JPG)
- extrae texto respetando estructura (cláusulas, secciones, numeración)

👉 Permite trabajar con documentos escaneados reales.

### 🔹 GPT-4o / GPT-4o-mini
Se utiliza en los agentes:
- análisis de contexto (Agente 1)
- detección de cambios (Agente 2)

👉 Permite razonamiento sobre texto legal.

---

## 🔗 LangChain
Se utiliza para:
- definir prompts estructurados
- orquestar los agentes
- manejar el flujo entre LLMs
- integrar callbacks (Langfuse)

👉 Es la base de la arquitectura multi-agente.

---

## 🧱 Pydantic
Se utiliza para:
- validar la salida del sistema
- garantizar formato JSON consistente
- evitar errores en producción

👉 Actúa como capa de control de calidad del output.

---

## 📊 Langfuse
Se utiliza para:
- trazabilidad completa del pipeline
- monitoreo de cada etapa (spans)
- análisis de inputs, outputs y latencia
- debugging y auditoría del sistema

👉 Permite entender cómo se comporta la IA internamente.

---

## ⚙️ python-dotenv
Se utiliza para:
- cargar variables de entorno desde `.env`
- gestionar credenciales de forma segura

👉 Evita hardcodear claves en el código.

---

## 📁 Estructura modular (arquitectura interna)
El proyecto sigue una arquitectura desacoplada:

- `agents/` → lógica de IA
- `services/` → integraciones externas
- `utils/` → utilidades
- `prompts/` → definición de comportamiento de agentes

👉 Facilita mantenimiento, escalabilidad y testing.
---

# ⚙️ Instalación (Mac / Antigravity)

brew install pyenv
pyenv install 3.11.9
pyenv local 3.11.9

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env

---

# 🚀 Cómo ejecutar

## Caso 1 (simple)
python src/main.py --original data/test_contracts/images/contract_1_fullstack.png --amendment data/test_contracts/images/amendment_1_2_fullstack.png

Salida:
2026-04-14 20:45:41 | INFO | contract-comparison-ai | Iniciando parsing del contrato original...
2026-04-14 20:45:45 | INFO | contract-comparison-ai | Iniciando parsing de la adenda...
2026-04-14 20:45:49 | INFO | contract-comparison-ai | Ejecutando ContextualizationAgent...
2026-04-14 20:46:08 | INFO | contract-comparison-ai | Ejecutando ExtractionAgent...
2026-04-14 20:46:14 | INFO | contract-comparison-ai | Validando salida final con Pydantic...
{
  "sections_changed": [
    "CLÁUSULA SEGUNDA - OBJETO",
    "CLÁUSULA TERCERA - FUNCIONES",
    "CLÁUSULA CUARTA - REMUNERACIÓN",
    "CLÁUSULA QUINTA - VIGENCIA"
  ],
  "topics_touched": [
    "alcance del servicio",
    "remuneración",
    "vigencia"
  ],
  "summary_of_the_change": "Se agregó la ampliación del alcance del contrato y la inclusión de nuevas funciones para el DESARROLLADOR, específicamente la integración con APIs externas y soporte correctivo de incidencias críticas. Se eliminó la remuneración anterior de USD 2,500, que fue modificada a USD 3,000 a partir del 01 de abril de 2026. Además, se modificó la vigencia del contrato, extendiéndola de 6 meses a 9 meses desde el 01 de enero de 2026. El impacto general del cambio es una mejora en las condiciones del servicio y un aumento en la remuneración, lo que puede influir en la planificación y ejecución de los servicios."
}

## Caso 2 (medio)
python src/main.py --original data/test_contracts/images/contract_2_pool.png --amendment data/test_contracts/images/amendment_2_1_pool.png

## Caso 3 (complejo)
python src/main.py --original data/test_contracts/images/contract_3_security.png --amendment data/test_contracts/images/amendment_3_1_security.png

---

# 🧪 Casos de prueba

## Caso 1
- ampliación de contrato

## Caso 2
- incremento de precio

## Caso 3
- múltiples cambios:
  - horario
  - feriados
  - condiciones laborales

---

# 🧠 Decisiones técnicas

### 🔹 2 agentes
Separación clara de responsabilidades.

### 🔹 GPT-4o Vision
Permite parsing fiel desde documentos escaneados.

### 🔹 Pydantic
Garantiza salida estructurada.

### 🔹 Langfuse
Permite observabilidad completa del pipeline.

---

# 📌 Nota

Para debugging se pueden usar archivos .txt, pero el flujo principal está diseñado para imágenes.
