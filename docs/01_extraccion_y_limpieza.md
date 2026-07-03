# Extracción y limpieza documental

## 1. Introducción

La etapa de extracción y limpieza documental es la primera fase funcional del pipeline RAG corporativo implementado en este repositorio. Su responsabilidad es transformar documentos PDF empresariales en una representación textual estructurada, trazable y apta para las fases posteriores de chunking, indexación y recuperación.

En el código actual, esta etapa está implementada principalmente en `src/extraccion_limpieza/` y se ejecuta desde la CLI principal `src/cli.py` mediante los comandos `process-file`, `process-all` y `pipeline`. La entrada real son archivos PDF ubicados, por defecto, en `PDFs/`. La salida por documento se escribe en una carpeta dentro de `outputs/` y contiene tres artefactos principales:

```text
document_raw.md
document_limpio.md
document_metadata.json
```

Los documentos empresariales que pretende tratar el sistema son heterogéneos: contratos, manuales, formaciones, procedimientos, folletos, documentos técnicos y formularios. Este tipo de corpus suele combinar texto narrativo, tablas, listas, cláusulas, encabezados repetidos, pies de página, campos vacíos, referencias legales, códigos, rutas, URLs o capturas con texto funcional. En un RAG, si esta información se extrae de forma incompleta o se limpia de forma agresiva, los chunks posteriores pueden perder contexto, BM25 puede indexar ruido, los embeddings pueden representar fragmentos poco informativos y la respuesta final puede apoyarse en evidencia incompleta.

Por este motivo, la etapa se divide en dos momentos diferenciados:

1. Extracción fiel de cada página del PDF con OpenAI.
2. Limpieza y canonicalización del documento completo, también con OpenAI, para generar un Markdown final preparado para chunking.

Esta separación entre documento bruto y documento limpio permite conservar una representación intermedia auditable (`document_raw.md`) y, al mismo tiempo, producir una versión más adecuada para recuperación (`document_limpio.md`).

## 2. Objetivos funcionales de la etapa

La etapa cumple los siguientes objetivos funcionales verificados en el código:

| Objetivo | Implementación verificada | Problema que evita en el RAG |
| --- | --- | --- |
| Obtener texto desde PDFs | `DocumentProcessor.process_file()` usa PyMuPDF y `OpenAIExtractionClient` para procesar páginas. | Evita depender directamente del PDF en chunking e indexación. |
| Generar una representación intermedia | `_build_raw_markdown()` crea `document_raw.md` con páginas y metadatos iniciales. | Permite auditar la extracción antes de la limpieza. |
| Preservar trazabilidad | `document_metadata.json` guarda hash, ruta, estado, seguridad y datos de procesamiento. | Permite reconstruir el origen de chunks y resultados. |
| Evitar reprocesado innecesario | `RegistryStore` consulta `outputs/document_registry.json` por hash SHA-256. | Reduce coste y evita duplicados de documentos ya procesados. |
| Validar fallos de extracción | `validate_extraction_result()` cancela si fallan todas las páginas o se supera el umbral configurado. | Evita generar documentos limpios vacíos o engañosos. |
| Limpiar y estructurar contenido | `_canonicalize_raw_markdown()` llama al prompt `document_structure_prompt.txt`. | Reduce ruido antes de chunking, BM25 y embeddings. |
| Preparar la interfaz con chunking | `document_limpio.md` y `document_metadata.json` son consumidos por `src/chunking/chunker.py`. | Mantiene un contrato estable entre fases. |

Justificación técnica razonable: en un RAG corporativo, la extracción no solo debe obtener texto, sino conservar entidades exactas, secciones, numeraciones y referencias críticas. La limpieza debe reducir ruido sin eliminar información relevante, porque tanto BM25 como embeddings son sensibles a la calidad textual de entrada: BM25 se ve afectado por tokens repetidos o irrelevantes, y los embeddings por fragmentos sin contenido semántico claro.

## 3. Ubicación dentro de la arquitectura global

Flujo real de la fase dentro del sistema:

```text
PDF fuente en PDFs/
    ↓
Cálculo de SHA-256 y consulta del registro
    ↓
Extracción página a página con OpenAI
    ↓
document_raw.md
    ↓
Limpieza/canonicalización con OpenAI
    ↓
document_limpio.md + document_metadata.json
    ↓
Chunking semántico
    ↓
chunks.json
    ↓
Indexación BM25 + embeddings OpenAI/Chroma
    ↓
Recuperación híbrida, reranking y generación
```

Esta etapa recibe:

- PDFs desde `PDF_INPUT_DIR`, por defecto `PDFs/`.
- Configuración desde `.env` mediante `load_settings()`.
- Prompts desde `prompts/page_extraction_prompt.txt` y `prompts/document_structure_prompt.txt`.

Esta etapa genera:

- `outputs/<slug>/document_raw.md`
- `outputs/<slug>/document_limpio.md`
- `outputs/<slug>/document_metadata.json`
- Actualización de `outputs/document_registry.json`

La consumen directamente:

- `src/chunking/chunker.py`, que espera `document_limpio.md` y `document_metadata.json`.
- De forma indirecta, BM25 y embeddings, ya que dependen del `chunks.json` generado desde el documento limpio.

Contratos que no deben romperse:

```text
document_raw.md          Salida auditable de extracción.
document_limpio.md       Entrada estándar del chunker.
document_metadata.json   Metadatos de trazabilidad, seguridad y estado.
```

## 4. Organización del código y responsabilidades

| Componente | Ruta | Responsabilidad | Entradas | Salidas | Dependencias principales |
| --- | --- | --- | --- | --- | --- |
| `DocumentProcessor` | `src/extraccion_limpieza/processor.py` | Orquestar hash, deduplicación, extracción, limpieza, metadata y registro. | PDF, `Settings`, nivel de seguridad opcional. | Carpeta en `outputs/` con raw, limpio y metadata. | `OpenAIExtractionClient`, PyMuPDF, prompts, registry. |
| `OpenAIExtractionClient` | `src/extraccion_limpieza/openai_client.py` | Llamar a OpenAI Responses API para extracción estructurada y texto limpio. | Prompt, imagen PNG o página PDF, prompt de limpieza. | `PageExtraction` o Markdown limpio. | `openai`, `pydantic`, `tenacity`. |
| Modelos de extracción | `src/extraccion_limpieza/schemas.py` | Definir el esquema de respuesta por página y estructuras auxiliares. | JSON de OpenAI. | Objetos Pydantic como `PageExtraction`. | `pydantic`. |
| Metadatos | `src/extraccion_limpieza/metadata.py` | Definir y escribir `document_metadata.json`. | Datos del PDF, hash, estado y calidad. | JSON de metadatos. | `pydantic`, `datetime`. |
| Registro | `src/extraccion_limpieza/registry.py` | Mantener registro por hash para evitar duplicados. | `document_registry.json`, metadata nueva. | Registro actualizado. | `pydantic`, `os.replace`. |
| Seguridad | `src/extraccion_limpieza/security.py` | Normalizar niveles `A`, `B`, `C`, `D` y aliases. | Nivel manual o por defecto. | `SecurityMetadata`. | `pydantic`. |
| Validación | `src/extraccion_limpieza/validation.py` | Validar que la extracción no sea completamente fallida. | Total de páginas, páginas extraídas, páginas fallidas. | Warnings o excepción. | Ninguna externa. |
| Utilidades PDF | `src/extraccion_limpieza/pdf_utils.py` | Listar PDFs, contar páginas, renderizar páginas, extraer página individual. | PDF y número de página. | PNG, PDF de una página, texto o slug. | `pymupdf`, `base64`. |
| Prompts | `src/extraccion_limpieza/prompts.py` | Cargar y renderizar prompts con `string.Template`. | Fichero de prompt y variables. | Prompt renderizado. | `string.Template`. |
| Limpieza determinista auxiliar | `src/extraccion_limpieza/cleaner.py` | Funciones de limpieza Markdown y reporte, cubiertas por tests. | Markdown y metadata. | Markdown limpio y `CleaningReport`. | `CleaningReport`, regex. |
| Reporte de limpieza | `src/extraccion_limpieza/cleaning_report.py` | Modelo de métricas y warnings de limpieza. | Datos acumulados por limpieza. | Objeto `CleaningReport`. | `pydantic`. |

Puntos de entrada reales:

```bash
python -m src.cli process-file "PDFs/documento.pdf"
python -m src.cli process-all
python -m src.cli pipeline
```

Funciones públicas relevantes:

- `DocumentProcessor.process_file()`
- `DocumentProcessor.process_all()`
- `load_settings()`
- `chunk_document_folder()` como consumidor posterior de `document_limpio.md`.

## 5. Proceso de extracción documental

### 5.1 Tipos de entrada admitidos

Implementación verificada: el flujo de extracción documental trabaja con PDFs. `list_pdfs()` en `src/extraccion_limpieza/pdf_utils.py` busca archivos `*.pdf` dentro de `PDF_INPUT_DIR`. No existe en el código actual un flujo funcional de ingesta para DOCX, TXT, HTML u otros formatos.

```python
def list_pdfs(pdf_dir: Path) -> list[Path]:
    if not pdf_dir.exists():
        return []
    return sorted(pdf_dir.glob("*.pdf"))
```

Limitación: añadir otros formatos requeriría nuevas rutas de extracción y contratos de entrada, porque el procesador actual asume operaciones de página propias de PDF.

### 5.2 Cálculo de hash y deduplicación

Antes de extraer, `DocumentProcessor.process_file()` calcula el SHA-256 del PDF con `calculate_sha256()`. Después consulta `RegistryStore.by_hash()` sobre `DOCUMENT_REGISTRY_PATH`.

Qué se hace técnicamente:

- Se resuelve la ruta del PDF.
- Se calcula `file_hash_sha256`.
- Se consulta el registro.
- Si existe una entrada con estado `processed`, `SKIP_DUPLICATES=true` y no se usa `--force`, se omite el reprocesado.

Problema que soluciona:

- Evita reprocesar documentos idénticos, lo que reduce coste de llamadas OpenAI y mantiene consistencia de salidas.

Ventaja para el RAG:

- Mantiene identificadores documentales estables asociados al hash.
- Reduce duplicados que podrían contaminar el índice y alterar rankings.

Limitación:

- El hash detecta identidad binaria del archivo, no equivalencia semántica. Dos PDFs con el mismo contenido pero diferente exportación pueden procesarse como distintos.

Impacto de eliminarlo:

- Aumentaría coste, duplicados y riesgo de versiones inconsistentes en `outputs/`.

### 5.3 Creación de carpeta de salida

El nombre de carpeta se genera con `safe_document_slug(pdf_path)`, que limpia caracteres no adecuados y usa el `stem` del PDF. La salida se crea en:

```text
outputs/<slug_del_documento>/
```

Antes de procesar, `_remove_intermediate_outputs()` elimina artefactos intermedios antiguos como `pages_json`, `pages_md`, `document_final.md`, `document_structure.json`, `extraction_report.json`, `cleaning_report.json` e `indexable_blocks.json`. Esta función no elimina los tres ficheros finales declarados en `FINAL_FILES`.

Justificación técnica razonable: mantener una carpeta por documento facilita auditoría, reindexación selectiva y trazabilidad desde chunk hasta PDF original.

### 5.4 Extracción página a página

La extracción se realiza en `DocumentProcessor._extract_pages()`, que itera de `1` a `total_pages`. Cada página se procesa con `_extract_page()`.

El modo de extracción se controla por `EXTRACTION_MODE`:

- `page_image`: renderiza la página como PNG mediante `render_page_to_png()`.
- `page_pdf`: extrae un PDF de una sola página mediante `extract_single_page_pdf()`.

Ambos modos llaman a OpenAI con un prompt basado en `prompts/page_extraction_prompt.txt` y un esquema JSON esperado construido desde `PageExtraction.model_json_schema()`.

Qué se hace técnicamente:

```text
PDF completo
  -> page_count()
  -> para cada página:
       -> render PNG o extraer PDF de una página
       -> render_prompt(...)
       -> OpenAI Responses API
       -> PageExtraction
```

Problema que soluciona:

- Los PDFs corporativos pueden ser visuales, maquetados o contener tablas/capturas. Procesar página a página limita el tamaño de cada llamada y permite conservar marcadores por página en el raw.

Ventaja para el RAG:

- El raw conserva una secuencia auditable.
- La extracción puede incluir texto visible, tablas, avisos y descripciones de elementos visuales relevantes si el modelo los devuelve.

Limitación:

- Depende de la calidad del modelo y del prompt.
- La reconstrucción global de estructura entre páginas no se resuelve en esta llamada, sino en la limpieza posterior.
- El coste escala con el número de páginas.

Impacto de cambiarlo:

- Una extracción de documento completo podría mejorar continuidad global, pero aumentaría riesgo de contexto excesivo y pérdida de control por página.

### 5.5 Esquema de extracción

`PageExtraction` define campos como:

- `document_name`
- `page_number`
- `total_pages`
- `page_type`
- `language`
- `title_candidates`
- `blocks`
- `tables`
- `visual_elements`
- `warnings`
- `page_markdown`

El campo que se usa para construir `document_raw.md` es `page_markdown`. Los demás campos sirven para estructura, trazabilidad y posibles warnings, aunque el flujo principal actual no persiste todos ellos por separado como ficheros intermedios.

El prompt de extracción exige una extracción fiel: no resumir, no limpiar, no traducir, preservar valores críticos y devolver JSON válido.

### 5.6 Reintentos y errores de extracción

`OpenAIExtractionClient._with_retries()` usa `tenacity` con:

- `stop_after_attempt(self.settings.max_retries)`
- `wait_exponential(multiplier=2, min=2, max=30)`
- reintento salvo `BadRequestError`
- logging antes de dormir (`before_sleep_log`)

Si una página falla, `_extract_pages()` registra la excepción con `logger.exception`, añade un warning textual y continúa con las siguientes páginas. Después `validate_extraction_result()` decide si el documento completo es aceptable.

Reglas verificadas:

- Si `total_pages <= 0`, se lanza error.
- Si `extracted_pages == 0`, se cancela.
- Si el ratio de páginas fallidas supera `MAX_FAILED_PAGE_RATIO`, se cancela.
- Si hay algunas páginas fallidas pero dentro del umbral, se añade warning.

Esto evita generar `document_limpio.md` cuando la extracción ha fallado completamente o de forma excesiva.

## 6. Proceso de limpieza y estructuración

### 6.1 Entrada de limpieza

La limpieza recibe:

- `raw_markdown`, generado por `_build_raw_markdown()`.
- `clean_metadata`, con `document_id`, `source_file`, `file_hash_sha256`, `security_level` y `extraction_model`.
- Lista de `PageExtraction` para estimar el tipo documental.

El artefacto de entrada real es conceptualmente `document_raw.md`, aunque dentro de `process_file()` se pasa como string inmediatamente después de escribirlo.

### 6.2 Limpieza con OpenAI

La función principal es `DocumentProcessor._clean_document()`. Para documentos no extensos, llama a:

```text
_canonicalize_raw_markdown()
  -> load_prompt(structure_prompt_path)
  -> render_prompt(...)
  -> OpenAIExtractionClient.canonicalize_document()
```

El prompt real es `prompts/document_structure_prompt.txt`. Este prompt solicita devolver únicamente Markdown final para `document_limpio.md`, sin JSON ni explicación.

Transformaciones solicitadas por el prompt:

- eliminar marcadores internos como `<!-- page: X -->`;
- eliminar comentarios HTML internos;
- eliminar headers y footers repetidos;
- eliminar números de página aislados;
- eliminar logos o contenido decorativo sin valor semántico;
- reconstruir párrafos fragmentados;
- mantener un único título `#`;
- usar `##`, `###` y, si procede, `####` para jerarquía;
- conservar tablas útiles o convertirlas a listas estructuradas;
- conservar URLs, credenciales, comandos, rutas, fechas, importes, versiones, códigos y referencias relevantes;
- conservar información funcional de capturas, formularios, pantallas o diagramas cuando sea recuperable.

Implementación verificada: estas transformaciones son instrucciones del prompt. No todas se validan después de forma determinista en el flujo principal.

### 6.3 Limpieza por lotes en documentos largos

Si `len(raw_markdown)` supera `CLEANING_SINGLE_PASS_MAX_CHARS`, `_clean_document()` divide el raw con `_split_raw_markdown_batches()`, usando `CLEANING_BATCH_MAX_CHARS`.

El splitting intenta respetar secciones de página detectadas por la expresión regular `RAW_PAGE_SPLIT_RE`, que localiza separadores `---` seguidos de `<!-- page: X -->`.

Flujo:

```text
document_raw.md largo
  -> separar cabecera y secciones de página
  -> construir batches con cabecera + páginas
  -> limpiar cada batch con OpenAI
  -> unir batches con _join_cleaned_batches()
  -> degradar H1 inicial en batches posteriores
```

Problema que soluciona:

- Reduce riesgo de superar límites de contexto o sufrir timeouts en documentos extensos.

Ventaja para el RAG:

- Permite procesar documentos largos manteniendo una salida única.

Limitación:

- La limpieza por lotes puede perder coherencia global entre secciones lejanas.
- No existe una llamada final de ensamblado semántico global; `_join_cleaned_batches()` concatena y ajusta encabezados.

Impacto de eliminarlo:

- Documentos largos podrían fallar por tamaño o coste, o requerir límites de modelo mayores.

### 6.4 Limpieza conservadora frente a destructiva

El proyecto adopta una limpieza conservadora orientada a RAG: elimina ruido y reorganiza estructura, pero el prompt insiste en no inventar, no traducir y no alterar significado. Esta decisión es adecuada para un sistema de recuperación porque el objetivo no es resumir el documento, sino preservar evidencia recuperable en una forma menos ruidosa.

Una limpieza destructiva, por ejemplo una compresión excesiva o un resumen ejecutivo, podría reducir tokens, pero tendría riesgos claros:

- eliminar cláusulas o condiciones secundarias que luego podrían ser consultadas;
- perder entidades exactas necesarias para BM25;
- producir embeddings de secciones demasiado abstractas;
- debilitar la trazabilidad entre respuesta y documento original.

### 6.5 Utilidades deterministas de limpieza

`src/extraccion_limpieza/cleaner.py` contiene una función `clean_markdown_for_indexing()` y utilidades para:

- eliminar comentarios HTML no relevantes;
- conservar marcadores de página;
- normalizar encabezados;
- clasificar y convertir ciertos tipos de tablas;
- detectar footers, números de página y elementos decorativos;
- extraer tokens críticos;
- generar `CleaningReport`.

Implementación verificada: esta función está cubierta por `tests/test_cleaner.py`. Sin embargo, en el flujo principal actual de `DocumentProcessor.process_file()`, la limpieza que produce `document_limpio.md` se realiza mediante `_canonicalize_raw_markdown()` y `OpenAIExtractionClient.canonicalize_document()`, no mediante `clean_markdown_for_indexing()`.

Aspecto pendiente de confirmar: si `cleaner.py` debe reincorporarse al flujo principal como validación no bloqueante, limpieza previa o herramienta de diagnóstico. El código actual no lo hace.

### 6.6 Validación del resultado limpio

El flujo principal registra un `CleaningReport(cleaning_version="2.0")`, pero no realiza una validación bloqueante completa del Markdown limpio. El reporte se actualiza en metadata con warnings y métricas, aunque en la ruta de canonicalización directa no se rellenan todas las métricas posibles de `cleaner.py`.

Esto implica:

- La calidad final depende de la respuesta del modelo y del prompt.
- El código cancela documentos con extracción fallida, pero no cancela por incumplimientos del prompt de limpieza.
- La preservación de tokens críticos se refleja en metadata como `critical_tokens_preserved`, pero en la ruta principal no existe comparación bloqueante raw-vs-limpio.

Justificación técnica razonable: una validación estricta de todos los tokens críticos podría impedir que la IA compacte o reorganice adecuadamente. No obstante, como recomendación futura, sería útil recuperar validaciones no bloqueantes para detectar pérdidas de URLs, códigos o credenciales.

## 7. Gestión de metadatos, trazabilidad y reproducibilidad

### 7.1 Identificador documental

`document_id_from_hash()` genera:

```text
doc_<primeros_12_caracteres_del_sha256>
```

Uso:

- Identificar el documento de forma estable mientras el archivo binario no cambie.
- Construir `chunk_id` en fases posteriores.
- Relacionar resultados de retrieval con documento origen.

### 7.2 Hash SHA-256

`calculate_sha256()` se usa antes del procesado. El hash se guarda en:

- `document_metadata.json`
- comentarios iniciales de `document_raw.md`
- `document_registry.json`
- posteriormente en `chunks.json`

Contribuye a:

- deduplicación;
- auditoría;
- detección de cambios;
- reindexaciones seguras.

### 7.3 Rutas y nombres

`DocumentMetadata` incluye:

- `source_file`
- `normalized_name`
- `original_path`
- `output_dir`

`safe_document_slug()` genera carpetas estables en `outputs/`.

Estos campos permiten reconstruir la relación:

```text
PDF original -> carpeta output -> raw/limpio/metadata -> chunks -> índices -> resultados
```

### 7.4 Seguridad

`SecurityMetadata` normaliza niveles:

```text
A public       level_id 0
B internal     level_id 1
C confidential level_id 2
D restricted   level_id 3
```

Aliases aceptados:

- `public`
- `internal`
- `confidential`
- `restricted`

El nivel se guarda en `document_metadata.json` y después se hereda en `chunks.json`. En retrieval, `security_level_id` permite aplicar `max_security_level`.

### 7.5 Estado de extracción y limpieza

`document_metadata.json` incluye:

```json
{
  "extraction": {
    "model": "gpt-5.4-mini",
    "status": "processed",
    "processed_at": "2026-01-01T00:00:00Z",
    "successful_pages": 10,
    "failed_pages": [],
    "prompt_version": "page_extraction_v2"
  },
  "cleaning": {
    "status": "processed",
    "cleaned_at": "2026-01-01T00:00:00Z",
    "version": "2.0"
  }
}
```

Uso:

- depuración de fallos;
- auditoría temporal;
- conocimiento del modelo usado;
- trazabilidad de warnings.

### 7.6 Registro de documentos

`RegistryStore` mantiene `DocumentRegistry` en `DOCUMENT_REGISTRY_PATH`, por defecto:

```text
outputs/document_registry.json
```

Si el registro no existe, se crea. Si está corrupto, se copia a un backup `*.corrupt_backup_*` y se inicia un registro vacío.

## 8. Interfaces, formatos de entrada y salida

### 8.1 Entrada

Formato real soportado en esta etapa:

```text
PDFs/documento.pdf
```

La CLI acepta rutas directas para `process-file`:

```bash
python -m src.cli process-file "PDFs/documento.pdf"
```

### 8.2 Documento bruto extraído

Ejemplo simplificado:

```markdown
<!-- document_id: doc_abc123 -->
<!-- source_file: documento.pdf -->
<!-- file_hash_sha256: abc123... -->
<!-- security_level: D -->
<!-- extraction_model: gpt-5.4-mini -->

# Documento: documento

---

<!-- page: 1 -->
<!-- page_type: content -->

## Sección detectada

Texto extraído de la página.
```

Este fichero debe entenderse como una representación fiel y auditable, no como entrada final óptima para retrieval.

### 8.3 Documento limpio

Ejemplo simplificado:

```markdown
# Título del documento

## Sección principal

Texto normalizado, sin cabeceras repetidas ni marcadores internos.

### Subsección

- Elemento relevante
- Otro elemento relevante
```

Propiedades esperadas antes del chunking:

- Markdown legible y estructurado.
- Un único título principal.
- Encabezados semánticos útiles.
- Sin metadatos internos obligatorios.
- Sin ruido visual sin valor recuperable.
- Con información crítica preservada cuando sea relevante.

### 8.4 JSON de metadatos

Ejemplo simplificado:

```json
{
  "document_id": "doc_abc123",
  "source_file": "documento.pdf",
  "normalized_name": "documento",
  "original_path": "PDFs\\documento.pdf",
  "output_dir": "outputs\\documento",
  "file_hash_sha256": "abc123...",
  "file_size_bytes": 123456,
  "page_count": 12,
  "security": {
    "level": "D",
    "level_id": 3,
    "label": "restricted",
    "classification_source": "manual",
    "classification_confidence": "high"
  },
  "extraction": {
    "model": "gpt-5.4-mini",
    "status": "processed",
    "processed_at": "2026-01-01T00:00:00Z",
    "successful_pages": 12,
    "failed_pages": [],
    "prompt_version": "page_extraction_v2"
  },
  "cleaning": {
    "status": "processed",
    "cleaned_at": "2026-01-01T00:00:00Z",
    "version": "2.0"
  },
  "quality": {
    "warnings": [],
    "critical_tokens_preserved": true,
    "missing_critical_tokens": []
  }
}
```

### 8.5 Nomenclatura de carpetas

```text
outputs/
  NombreDocumento/
    document_raw.md
    document_limpio.md
    document_metadata.json
```

Tras chunking, se añade:

```text
chunks.json
```

## 9. Configuración y ejecución

### 9.1 Requisitos previos

Instalar dependencias:

```bash
pip install -r requirements.txt
```

Configurar `.env` con valores seguros. No incluir secretos en documentación:

```env
OPENAI_API_KEY=tu_api_key
OPENAI_EXTRACTION_MODEL=gpt-5.4-mini
PDF_INPUT_DIR=PDFs
OUTPUT_DIR=outputs
PAGE_RENDER_DPI=220
MAX_RETRIES=3
REQUEST_TIMEOUT=120
EXTRACTION_MODE=page_image
MAX_FAILED_PAGE_RATIO=0.5
DEFAULT_SECURITY_LEVEL=D
DOCUMENT_REGISTRY_PATH=outputs/document_registry.json
SKIP_DUPLICATES=true
CLEANING_SINGLE_PASS_MAX_CHARS=120000
CLEANING_BATCH_MAX_CHARS=60000
```

Variables verificadas en `src/config.py`:

| Variable | Uso |
| --- | --- |
| `OPENAI_API_KEY` | Cliente OpenAI para extracción y limpieza. |
| `OPENAI_EXTRACTION_MODEL` | Modelo de extracción/canonicalización. |
| `PDF_INPUT_DIR` | Carpeta de PDFs de entrada. |
| `OUTPUT_DIR` | Carpeta de salida. |
| `PAGE_RENDER_DPI` | Resolución de render en modo `page_image`. |
| `MAX_RETRIES` | Reintentos de llamadas OpenAI. |
| `REQUEST_TIMEOUT` | Timeout del cliente OpenAI. |
| `EXTRACTION_MODE` | `page_image` o `page_pdf`. |
| `MAX_FAILED_PAGE_RATIO` | Umbral máximo de páginas fallidas. |
| `DEFAULT_SECURITY_LEVEL` | Nivel `A`, `B`, `C` o `D` por defecto. |
| `DOCUMENT_REGISTRY_PATH` | Ruta del registro de documentos. |
| `SKIP_DUPLICATES` | Omite documentos ya vistos por hash si no hay `--force`. |
| `CLEANING_SINGLE_PASS_MAX_CHARS` | Tamaño máximo para limpieza en una llamada. |
| `CLEANING_BATCH_MAX_CHARS` | Tamaño aproximado de lotes de limpieza. |

### 9.2 Comandos reales

Procesar un PDF:

```bash
python -m src.cli process-file "PDFs/documento.pdf"
```

Forzar reprocesado:

```bash
python -m src.cli process-file "PDFs/documento.pdf" --force
```

Definir nivel de seguridad:

```bash
python -m src.cli process-file "PDFs/documento.pdf" --security-level D
python -m src.cli process-file "PDFs/documento.pdf" --security-level confidential
```

Procesar todos los PDFs:

```bash
python -m src.cli process-all
python -m src.cli process-all --force
```

Ejecutar pipeline completo desde procesado hasta chunking y BM25 por defecto:

```bash
python -m src.cli pipeline
```

Sobrescribir modelo solo para una ejecución:

```bash
python -m src.cli --model gpt-5.4-mini process-file "PDFs/documento.pdf"
```

Ajustar nivel de log:

```bash
python -m src.cli --log-level DEBUG process-file "PDFs/documento.pdf"
```

### 9.3 Comportamiento ante artefactos existentes

- Si el hash ya está registrado y `SKIP_DUPLICATES=true`, se salta el documento salvo que se use `--force`.
- Si se usa `--force`, se reprocesa y se pueden sobrescribir `document_raw.md`, `document_limpio.md` y `document_metadata.json`.
- `_remove_intermediate_outputs()` elimina artefactos intermedios antiguos, no los ficheros finales principales.

### 9.4 Salidas de consola y logging

El procesador usa `print()` para mensajes CLI como:

```text
[HASH] Calculando SHA-256...
[EXTRACT] Extrayendo contenido del PDF...
[CLEAN] Generando document_limpio.md canonico con IA...
[DONE] Documento procesado correctamente.
```

La librería interna usa `logging` para excepciones, reintentos y mensajes de diagnóstico.

## 10. Decisiones técnicas y justificación

| Decisión implementada | Evidencia en código | Problema que resuelve | Ventajas | Limitaciones o riesgos | Impacto sobre el RAG |
| --- | --- | --- | --- | --- | --- |
| Procesar PDFs página a página | `DocumentProcessor._extract_pages()` y `_extract_page()` | Evita llamadas demasiado grandes y permite control por página. | Trazabilidad por página y tolerancia parcial a fallos. | Puede perder continuidad global hasta la limpieza. | Facilita raw auditable y reduce fallos totales. |
| Soportar `page_image` y `page_pdf` | `load_settings()` valida `EXTRACTION_MODE`; `_extract_page()` bifurca. | Diferentes PDFs pueden requerir imagen o PDF de página. | Flexibilidad operativa. | No hay selección automática por documento. | Mejora adaptabilidad de extracción. |
| Usar OpenAI con esquema Pydantic | `OpenAIExtractionClient._responses_json()` y `PageExtraction` | Necesidad de salida estructurada. | Validación de campos y formato. | Dependencia externa y coste. | Reduce ambigüedad en extracción. |
| Usar Markdown como representación intermedia | `_build_raw_markdown()` y prompt de limpieza | Necesidad de formato legible y procesable. | Compatible con chunking por encabezados y tablas. | Markdown generado por IA puede tener inconsistencias. | Facilita chunking semántico. |
| Separar raw y limpio | `document_raw.md` y `document_limpio.md` en `process_file()` | Diferenciar auditoría de representación optimizada. | Permite revisar extracción y limpiar sin perder referencia. | Duplica artefactos. | Mejora trazabilidad y calidad de entrada a chunking. |
| Persistir metadata JSON | `write_document_metadata()` | Necesidad de trazabilidad y seguridad. | Metadatos estructurados consumibles por fases posteriores. | Requiere mantener compatibilidad de esquema. | Permite filtros y auditoría. |
| Hash SHA-256 y registro | `calculate_sha256()`, `RegistryStore` | Reprocesado y duplicados. | Ahorro de coste y estabilidad. | Identifica binarios, no equivalencia semántica. | Evita duplicados en índices. |
| Limpieza conservadora vía prompt | `document_structure_prompt.txt` | Ruido documental perjudica retrieval. | Elimina cabeceras, pies y ruido manteniendo contenido útil. | Depende de cumplimiento del modelo. | Mejora calidad de chunks e índices. |
| Limpieza por lotes | `_split_raw_markdown_batches()` y `_join_cleaned_batches()` | Documentos largos pueden superar contexto. | Escala a documentos extensos. | Posible pérdida de coherencia global. | Permite procesar corpus más amplio. |
| Configuración externa | `load_settings()` y `.env.example` | Necesidad de adaptar rutas/modelos/umbrales. | Reproducibilidad y flexibilidad. | Configuración incorrecta produce fallos tempranos. | Permite ajustar coste/calidad sin tocar código. |

## 11. Errores, robustez y casos límite

### Validaciones de configuración

`load_settings()` valida:

- presencia de `OPENAI_API_KEY` si `require_api_key=True`;
- `EXTRACTION_MODE` dentro de `page_image` o `page_pdf`;
- `DEFAULT_SECURITY_LEVEL` dentro de `A`, `B`, `C`, `D`.

Esto previene errores tardíos durante llamadas externas.

### Validación de extracción

`validate_extraction_result()` evita tres casos:

- PDF sin páginas procesables;
- cero páginas extraídas;
- ratio de fallos superior a `MAX_FAILED_PAGE_RATIO`.

### Reintentos de OpenAI

`OpenAIExtractionClient` reintenta errores salvo `BadRequestError`. Este diseño distingue entre errores potencialmente transitorios y errores de petición inválida.

### Registro corrupto

`RegistryStore._load()` crea un backup si `document_registry.json` no puede parsearse. Esto evita perder completamente la capacidad de continuar procesando, aunque no recupera automáticamente el registro anterior.

### Prompts vacíos o mal renderizados

`load_prompt()` lanza error si el fichero no existe o está vacío. `render_prompt()` usa `string.Template` y lanza `PromptTemplateError` si falta una variable. Usar `string.Template` evita conflictos con llaves `{}` presentes en ejemplos JSON dentro de los prompts.

### Documentos extensos

La limpieza por lotes evita depender siempre de una única llamada al modelo. La división intenta respetar páginas extraídas.

### Limitaciones actuales

- El pipeline de entrada está centrado en PDF.
- La extracción y limpieza dependen de OpenAI.
- No existe OCR local especializado; en modo `page_image`, la interpretación visual se delega al modelo.
- No hay evaluación automática de calidad de extracción contra ground truth.
- La limpieza final no se valida de forma bloqueante contra el raw.
- Las tablas complejas dependen de la extracción y canonicalización del modelo.
- El flujo principal no persiste ficheros intermedios por página, aunque el raw sí conserva las páginas en Markdown.
- No hay versionado formal de artefactos por corrida; `--force` puede sobrescribir salidas.
- La función determinista `clean_markdown_for_indexing()` existe y está testeada, pero no es la ruta principal de limpieza en `DocumentProcessor`.
- El código no confirma soporte funcional para DOCX, TXT u otros formatos.

## 12. Relación con chunking, indexación y retrieval

El módulo de chunking (`src/chunking/chunker.py`) depende directamente de la calidad de `document_limpio.md`. Lee encabezados Markdown, tablas, listas, cláusulas y marcadores de página si existieran en documentos antiguos. A partir de esa estructura genera `section_path`, `content`, `content_for_embedding` y `content_for_bm25`.

Relación técnica:

- Si el documento limpio conserva encabezados coherentes, `section_path` aporta contexto a cada chunk.
- Si elimina ruido repetitivo, BM25 no indexa tokens de cabeceras o pies irrelevantes.
- Si conserva términos exactos, BM25 puede recuperar por coincidencia léxica.
- Si agrupa contenido relacionado, los embeddings representan unidades semánticas más coherentes.
- Si mantiene metadatos en `document_metadata.json`, los chunks heredan `security_level` y `security_level_id`.
- Si el documento limpio pierde condiciones, importes, fechas o excepciones, la generación final no podrá recuperarlas ni citarlas.

La recuperación híbrida posterior combina resultados de BM25 y embeddings mediante RRF. Por tanto, la limpieza debe servir a ambos tipos de recuperación:

- BM25 necesita términos literales, códigos, nombres propios y estructura textual no contaminada.
- Embeddings necesitan fragmentos con contexto semántico suficiente.

El reranking mediante Jina API recibe candidatos ya recuperados. Si la fase de extracción/limpieza produce chunks incompletos o mal segmentados, el reranker solo puede ordenar evidencia deficiente; no puede reconstruir información perdida.

Finalmente, `OllamaRAGGenerator` construye contexto numerado desde resultados híbridos. La calidad de la respuesta final depende de que esos resultados contengan contenido completo, trazable y correctamente seccionado.

## 13. Recomendaciones de evolución futura

| Mejora propuesta | Problema que resolvería | Módulo afectado | Beneficio esperado | Riesgo o coste | Prioridad | Criterio de validación |
| --- | --- | --- | --- | --- | --- | --- |
| Validación no bloqueante de tokens críticos | Detectar pérdidas de URLs, códigos, fechas o rutas tras limpieza. | `processor.py`, `cleaner.py`, `metadata.py` | Mayor auditabilidad sin impedir limpieza flexible. | Falsos positivos y ruido en warnings. | Alta | Comparar raw vs limpio en documentos representativos y revisar warnings. |
| Evaluación manual de extracción | Medir si el raw conserva información clave. | `tests/`, posible `data/evaluation/` | Base objetiva para ajustar prompts. | Requiere dataset anotado. | Alta | Conjunto de PDFs con campos esperados y cobertura medida. |
| Validación estructural de Markdown limpio | Detectar múltiples H1, secciones vacías o tablas rotas. | `processor.py` o nuevo validador | Reduce errores antes de chunking. | Puede requerir tolerancia por tipo documental. | Media | Tests con documentos sintéticos y muestras reales. |
| OCR o extracción local especializada | Reducir dependencia total del modelo en PDFs escaneados. | `pdf_utils.py`, `processor.py` | Mayor control y posible reducción de coste. | Complejidad técnica y dependencias. | Media | Comparar calidad/coste frente a modo `page_image`. |
| Persistencia opcional de páginas estructuradas | Depurar respuestas `PageExtraction` completas. | `processor.py` | Mejor diagnóstico de errores de extracción. | Más artefactos en disco. | Baja | Modo opcional que no altere contratos finales. |
| Versionado de corridas | Evitar sobrescrituras con `--force`. | `processor.py`, estructura `outputs/` | Mejor reproducibilidad experimental. | Cambia gestión de rutas y consumidores. | Media | Poder comparar dos corridas sin romper chunking. |
| Clasificación documental explícita | Adaptar prompts/validaciones por tipo de documento. | `processor.py`, prompts | Limpieza más específica para contratos, manuales o formularios. | Riesgo de clasificación errónea. | Baja | Dataset de tipos documentales y revisión manual. |

Estas recomendaciones no están implementadas como tal en el código actual; son propuestas derivadas de las limitaciones observadas y del diseño existente.

## 14. Conclusión

La etapa de extracción y limpieza constituye la base informacional del sistema RAG. En la implementación actual, transforma PDFs en dos representaciones complementarias: `document_raw.md`, orientado a fidelidad y auditoría, y `document_limpio.md`, orientado a chunking e indexación. Además, mantiene `document_metadata.json` como soporte de trazabilidad, seguridad, reproducibilidad y control de estado.

Las principales garantías que aporta son:

- identificación estable mediante hash;
- deduplicación por registro;
- control de fallos de extracción;
- separación entre extracción fiel y documento limpio;
- metadatos estructurados;
- contrato estable con chunking.

Los principales riesgos mitigados son la generación de documentos vacíos, el reprocesado innecesario, la pérdida de trazabilidad y la indexación directa de ruido documental. Sin embargo, la fase conserva limitaciones importantes: depende de servicios externos, de prompts y de la calidad del modelo; no valida de forma automática todos los incumplimientos posibles del documento limpio; y no implementa entrada no PDF.

Para mantener la compatibilidad con el resto del pipeline, cualquier evolución debe preservar los contratos de salida, especialmente `document_limpio.md` y `document_metadata.json`, y verificar que el chunking sigue generando `chunks.json` con los campos que consumen BM25, embeddings, recuperación híbrida y generación.
