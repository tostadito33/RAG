# Chunking documental

## 1. Introducción

El chunking es la etapa que transforma un documento limpio completo en unidades textuales menores, trazables y recuperables. En el pipeline RAG de este repositorio, esta fase se sitúa después de la extracción y limpieza documental y antes de la indexación BM25 y vectorial.

Un documento completo no suele ser una unidad adecuada para recuperación porque puede contener múltiples temas, secciones, cláusulas, tablas o procedimientos. Indexarlo como una sola pieza dificultaría recuperar respuestas concretas y obligaría a introducir demasiado contexto en el modelo final. Por el contrario, dividir el texto de manera puramente mecánica, sin respetar secciones o bloques semánticos, puede separar una explicación de su título, fragmentar una tabla o romper la relación entre una lista y su contexto.

El módulo de chunking implementado intenta equilibrar esos dos riesgos. Lee `document_limpio.md`, interpreta su estructura Markdown, detecta encabezados, tablas, listas, preguntas frecuentes y patrones legales, y genera `chunks.json` con campos específicos para:

- contenido recuperable;
- texto enriquecido para embeddings;
- texto contextualizado para BM25;
- metadatos de trazabilidad;
- seguridad;
- tamaño y control de indexación.

La calidad de esta fase afecta directamente a BM25, embeddings, recuperación híbrida, reranking y generación. Si un chunk es demasiado pequeño, puede carecer de contexto; si es demasiado grande, puede mezclar temas o reducir precisión. Si pierde metadatos, no se podrán aplicar filtros ni citar adecuadamente las fuentes.

## 2. Objetivos funcionales de la etapa

| Objetivo funcional | Implementación verificada | Problema que evita en fases posteriores |
| --- | --- | --- |
| Dividir documentos limpios en unidades recuperables | `chunk_document_folder()` y `_build_chunks()` en `src/chunking/chunker.py`. | Evita indexar documentos completos y mejora la granularidad de recuperación. |
| Preservar jerarquía documental | `_parse_markdown()` mantiene `section_path` a partir de encabezados Markdown. | Permite contextualizar cada chunk con su sección. |
| Respetar límites de tamaño | Constantes `CHUNK_MIN_TOKENS`, `CHUNK_TARGET_TOKENS`, `CHUNK_MAX_TOKENS` y lógica de splitting. | Reduce chunks excesivamente largos o demasiado fragmentarios. |
| Fusionar bloques pequeños compatibles | `_merge_small_blocks()` y lógica `pending` en `_build_chunks()`. | Evita chunks minúsculos sin contexto suficiente. |
| Dividir bloques largos | `_split_block()`, `_split_table()`, `_split_list()` y `_split_text_by_tokens()`. | Evita que bloques largos superen el tamaño máximo esperado. |
| Tratar tablas y listas de forma diferenciada | Detección con `TABLE_LINE_RE` y tipo `bullet_list`. | Reduce el riesgo de fragmentar estructuras con relaciones internas. |
| Generar textos específicos para indexación | `_embedding_text()` y `_bm25_text()`. | Adapta el contenido a embeddings y BM25 sin duplicar lógica en indexadores. |
| Preservar trazabilidad | `Chunk` conserva `document_id`, `source_file`, `file_hash_sha256`, `pages`, `section_path`. | Permite reconstruir origen del resultado. |
| Heredar seguridad | `_security_values()` usa metadata y aliases de `src.extraccion_limpieza.security`. | Permite filtros posteriores por nivel de seguridad. |
| Actualizar metadatos del documento | `_update_metadata()` añade sección `chunking` a `document_metadata.json`. | Permite auditar versión, estrategia, número de chunks y warnings. |

Justificación técnica: en un sistema RAG, los chunks son la unidad operativa de recuperación. Deben ser suficientemente específicos para responder consultas concretas, pero suficientemente completos para no perder contexto. La implementación actual usa reglas estructurales y de longitud, no modelos semánticos adicionales, para mantener el proceso determinista, ligero y reproducible.

## 3. Ubicación dentro de la arquitectura global

Flujo real:

```text
PDF original
    ↓
Extracción y limpieza con OpenAI
    ↓
outputs/<documento>/document_limpio.md
outputs/<documento>/document_metadata.json
    ↓
Chunking
    ↓
outputs/<documento>/chunks.json
document_metadata.json actualizado con sección chunking
    ↓
Indexación BM25 sobre content_for_bm25
Indexación vectorial sobre content_for_embedding
    ↓
Recuperación híbrida BM25 + embeddings
    ↓
RRF, reranking y generación con Ollama
```

El módulo de chunking recibe exactamente:

```text
outputs/<documento>/document_limpio.md
outputs/<documento>/document_metadata.json
```

Genera:

```text
outputs/<documento>/chunks.json
```

y modifica:

```text
outputs/<documento>/document_metadata.json
```

Componentes consumidores:

- `src/indexing/bm25/`: consume `chunks.json`, especialmente `content_for_bm25`.
- `src/indexing/embeddings/`: consume `chunks.json`, especialmente `content_for_embedding`.
- `src/retrieval/hybrid/`: consume los resultados de BM25 y embeddings, que dependen de los campos generados por chunking.
- `src/generation/ollama/`: no consume `chunks.json` directamente, pero recibe resultados derivados de esos chunks.

Contratos de datos críticos:

- `chunks.json` debe contener una clave raíz `chunks`.
- Cada chunk debe tener `chunk_id`, `document_id`, `source_file`, `content`, `content_for_embedding`, `content_for_bm25`, `section_path` y seguridad.
- Cambiar nombres de campos exige actualizar BM25, embeddings, retrieval, tests y documentación.

Si cambia el formato de `chunks.json` sin actualizar consumidores, las fases posteriores pueden fallar al cargar chunks, indexar contenido vacío, perder filtros de seguridad o generar resultados sin trazabilidad.

## 4. Organización del código y responsabilidades

El código de chunking está concentrado en un único archivo funcional:

| Componente | Ruta | Responsabilidad | Entradas | Salidas | Dependencias |
| --- | --- | --- | --- | --- | --- |
| `Chunk` | `src/chunking/chunker.py` | Modelo dataclass de un chunk y serialización a dict. | Campos generados desde bloque y metadatos. | Diccionario para `chunks.json`. | `dataclasses`, `typing`. |
| `ParsedBlock` | `src/chunking/chunker.py` | Representar bloques intermedios extraídos del Markdown. | Texto, ruta de sección, páginas, tipo. | Bloques para `_build_chunks()`. | `dataclasses`. |
| `ChunkingResult` | `src/chunking/chunker.py` | Resultado de ejecución de chunking. | Ruta de salida y estado. | Objeto con `chunks_file`, `num_chunks`, `warnings`, `skipped`. | `dataclasses`, `Path`. |
| `chunk_document_folder()` | `src/chunking/chunker.py` | Punto de entrada para chunking de un documento procesado. | Carpeta con `document_limpio.md` y `document_metadata.json`. | `chunks.json` y metadata actualizada. | `json`, `Path`, funciones internas. |
| `chunk_all_documents()` | `src/chunking/chunker.py` | Ejecutar chunking sobre todas las carpetas válidas de `outputs/`. | Directorio de outputs. | Lista de `ChunkingResult`. | `chunk_document_folder()`. |
| `_parse_markdown()` | `src/chunking/chunker.py` | Convertir Markdown limpio en bloques semánticos. | Markdown completo. | Frontmatter y lista de `ParsedBlock`. | Regex de encabezados, páginas, tablas. |
| `_build_chunks()` | `src/chunking/chunker.py` | Fusionar bloques pequeños y convertir bloques en chunks. | Bloques, metadata y seguridad. | Lista de `Chunk` y warnings. | `_merge_small_blocks()`, `_block_to_chunks()`. |
| `_split_block()` | `src/chunking/chunker.py` | Dividir bloques largos según tipo. | `ParsedBlock`. | Lista de partes textuales. | `_split_table()`, `_split_list()`, `_split_text_by_tokens()`. |
| `_validate_chunks()` | `src/chunking/chunker.py` | Validar campos obligatorios, tamaño y tokens críticos. | Chunks y Markdown fuente. | Lista de warnings. | Regex `CRITICAL_TOKEN_RE`. |
| `_update_metadata()` | `src/chunking/chunker.py` | Añadir sección `chunking` a metadata. | Ruta metadata, chunks, warnings. | `document_metadata.json` actualizado. | `datetime`, `statistics.mean`. |
| `_write_chunks_json()` | `src/chunking/chunker.py` | Persistir salida de chunks. | Ruta, metadata plana, chunks. | `chunks.json`. | `json`. |

Puntos de entrada públicos exportados en `src/chunking/__init__.py`:

```python
from src.chunking.chunker import Chunk, ChunkingResult, chunk_all_documents, chunk_document_folder
```

Puntos de entrada CLI reales:

```bash
python -m src.cli chunk-file "outputs/NombreDocumento"
python -m src.cli chunk-file "outputs/NombreDocumento" --force
python -m src.cli chunk-all
python -m src.cli chunk-all --force
python -m src.cli pipeline
```

No existe una CLI propia bajo `src/chunking/`; la ejecución se hace desde `src.cli`.

## 5. Modelo de datos de entrada

### Entrada documental

El chunker espera una carpeta de documento ya procesado:

```text
outputs/NombreDocumento/
  document_limpio.md
  document_metadata.json
```

`document_limpio.md` es Markdown producido por la fase de limpieza. El código admite:

- frontmatter YAML simple al inicio, si existe;
- encabezados Markdown `#` a `######`;
- marcadores antiguos de página `<!-- page: X -->`, si existen;
- párrafos;
- listas en texto Markdown;
- tablas Markdown;
- secciones legales o FAQ detectadas por patrones.

`document_metadata.json` aporta:

- `document_id`
- `source_file`
- `file_hash_sha256`
- `security.level`

El chunker no llama a OpenAI, no lee PDFs y no usa prompts.

### Ejemplo simplificado de entrada

```markdown
---
document_id: doc_demo
source_file: documento.pdf
file_hash_sha256: abc123
security_level: D
---

# Contrato de ejemplo

<!-- page: 1 -->

## CLÁUSULA PRIMERA Objeto

El cliente recibe soporte técnico y acceso remoto.

### 1.1.- Alcance

- Revisión de incidencias.
- Acceso a nuevas versiones.

## Tabla de servicios

| Servicio | Descripción |
| --- | --- |
| Soporte | Atención remota |
| Versiones | Actualizaciones disponibles |
```

El frontmatter no es obligatorio si `document_metadata.json` contiene los campos necesarios. La función `_flat_metadata()` usa primero `document_metadata.json` y recurre al frontmatter como fallback para algunos campos.

### Propiedades esperadas del documento limpio

Para que el chunking sea efectivo, el documento limpio debería:

- tener encabezados Markdown coherentes;
- agrupar contenido relacionado bajo secciones claras;
- evitar headers, footers y ruido repetitivo;
- preservar tablas útiles en Markdown cuando sea posible;
- conservar listas con su contexto;
- mantener marcadores de página si se desea trazabilidad por página, aunque el prompt actual de limpieza tiende a eliminarlos;
- conservar información crítica como fechas, códigos, importes o referencias legales.

### Dependencia respecto a la limpieza documental

El chunking depende de la estructura generada por la fase de limpieza. Algunos errores de extracción o limpieza pueden afectar a la segmentación:

- títulos mal detectados pueden producir `section_path` incorrectos;
- párrafos fusionados pueden generar bloques grandes que deban partirse por ventanas;
- tablas destruidas pueden perder el tratamiento especial de `_split_table()`;
- ruido repetitivo puede contaminar `content_for_bm25` y `content_for_embedding`;
- pérdida de jerarquía puede hacer que varios temas queden bajo una sección genérica;
- texto demasiado fragmentado puede producir bloques pequeños que se fusionen de forma heurística;
- eliminación de marcadores de página deja `pages` vacío en los chunks.

Estos ejemplos son riesgos técnicos derivados del diseño; no implican que ocurran siempre ni que estén cuantificados experimentalmente.

## 6. Estrategia de segmentación implementada

La estrategia declarada en código es:

```python
CHUNKING_STRATEGY = "semantic_hierarchical_hybrid"
```

Este nombre corresponde a una combinación de:

- parsing jerárquico Markdown;
- detección heurística de tipos de bloque;
- fusión de bloques pequeños compatibles;
- división de bloques largos por tabla, lista o ventanas de tokens;
- generación de textos diferenciados para BM25 y embeddings.

No hay evidencia de uso de embeddings, TF-IDF, clustering, puntuación semántica neuronal, parent-child retrieval real ni expansión contextual posterior dentro del módulo de chunking.

### 6.1 Parsing jerárquico del Markdown

`_parse_markdown()` recorre las líneas del documento limpio. Mantiene una pila `section_stack` de encabezados. Cuando detecta un encabezado con `HEADING_RE`, calcula su nivel semántico mediante `_semantic_heading_level()` y actualiza la pila.

Qué hace técnicamente:

- `#`, `##`, `###`, etc. forman jerarquía.
- Patrones legales pueden reajustar nivel a 2 o 3.
- Preguntas FAQ pueden ajustarse a nivel 2.
- Cada bloque generado conserva `section_path`.

Problema que resuelve:

- Evita que un chunk quede sin contexto de sección.

Ventaja:

- `section_path` se usa para enriquecer embeddings y BM25.

Limitación:

- Depende de que el Markdown limpio tenga encabezados útiles.
- Los patrones legales están basados en regex y pueden no cubrir todas las variantes.

Impacto:

- Mejor contexto para BM25, embeddings y generación; si se modifica, puede cambiar la granularidad y el significado de `section_path`.

### 6.2 Detección de páginas

`PAGE_RE` detecta líneas como:

```text
<!-- page: 3 -->
```

Si existen, se asignan a `current_page` y se añaden a los bloques posteriores. Si no existen, `pages` queda vacío.

Ventaja:

- Permite trazabilidad por página cuando el documento limpio conserva esos marcadores.

Limitación:

- El prompt actual de limpieza solicita eliminar marcadores raw, por lo que muchos documentos limpios pueden no conservar páginas.

Impacto:

- Sin páginas, la trazabilidad sigue existiendo por documento y sección, pero no por página.

### 6.3 Tablas

Las líneas que cumplen `TABLE_LINE_RE` se agrupan en un bloque de tipo `table`. Si una tabla supera el tamaño máximo, `_split_table()` conserva cabecera y separador cuando detecta una tabla Markdown estándar.

Qué hace técnicamente:

- Agrupa líneas consecutivas de tabla.
- Para tablas largas, repite cabecera en cada parte.
- Usa `CHUNK_TARGET_TOKENS` como umbral de partición por filas.

Problema que resuelve:

- Evita separar filas sin cabecera.

Limitación:

- Solo trata tablas Markdown. Si la limpieza convierte una tabla a texto no tabular, se tratará como bloque normal.

Impacto:

- Mejora interpretabilidad de tablas en embeddings y respuesta final.

### 6.4 Listas

`_infer_block_type()` clasifica como `bullet_list` líneas cuyo primer contenido coincide con `^\s*[-*+]\s+`. Si un bloque de lista supera el máximo, `_split_list()` agrupa líneas hasta que el candidato supera `CHUNK_MAX_TOKENS`.

Ventaja:

- Intenta no cortar listas por ventanas arbitrarias de palabras.

Limitación:

- La detección se basa en la primera línea y en bullets simples. Listas numeradas pueden quedar como texto general salvo que encajen en patrones legales.

### 6.5 FAQ y cláusulas legales

El código incluye patrones:

- `FAQ_RE`
- `LEGAL_SECTION_RE`
- `LEGAL_SUBSECTION_RE`

Cuando `_infer_block_type()` detecta FAQ, cláusulas o subcláusulas, puede forzar un `flush()` del buffer para crear bloques separados.

En `_block_to_chunks()`, si el bloque efectivo es `faq`, añade la pregunta de `section_path` al contenido si no está ya presente.

Ventaja:

- Las preguntas y cláusulas tienden a quedar autocontenidas.

Limitación:

- Depende de patrones textuales y puede fallar con documentos que usan nomenclatura diferente.

### 6.6 Fusión de bloques pequeños

Hay dos niveles de fusión:

1. `_merge_small_blocks()` fusiona bloques consecutivos si:
   - tienen el mismo `section_path`;
   - no son FAQ, tabla, cláusula legal ni subcláusula;
   - al menos uno es menor que `CHUNK_MIN_TOKENS`;
   - la combinación no supera `CHUNK_MAX_TOKENS`.

2. `_build_chunks()` mantiene un bloque `pending` y fusiona otro bloque pequeño si `_can_merge()` lo permite.

Problema que resuelve:

- Evita chunks excesivamente cortos y poco informativos.

Limitación:

- La fusión es local y heurística; no evalúa similitud semántica con embeddings.

Impacto:

- Aumenta contexto para embeddings y respuestas, pero podría unir fragmentos cercanos que no sean suficientemente equivalentes si comparten sección.

### 6.7 División de bloques largos

`_split_block()` decide:

```text
si bloque <= CHUNK_MAX_TOKENS -> no dividir
si bloque es tabla -> _split_table()
si bloque es lista -> _split_list()
si no -> _split_text_by_tokens()
```

`_split_text_by_tokens()` intenta dividir por párrafos. Si un párrafo o grupo sigue siendo largo, `_split_large_paragraph()` usa ventanas de palabras con solapamiento aproximado.

Ventaja:

- Prioriza cortes por párrafo antes de recurrir a ventanas.

Limitación:

- El solapamiento se aproxima en palabras a partir de la relación palabras/tokens; no es una ventana exacta de tokens.

### 6.8 Generación de contenido para indexación

Cada chunk contiene tres variantes:

- `content`: texto base.
- `content_for_embedding`: añade `Documento:` y `Sección:` antes del contenido.
- `content_for_bm25`: concatena `source_file`, `section_path` y contenido.

Justificación técnica:

- Embeddings se benefician de contexto explícito y legible.
- BM25 se beneficia de términos de documento y sección añadidos al campo indexado.

Limitación:

- Aumenta longitud de texto indexado.
- Si `section_path` es incorrecto, el contexto añadido también lo será.

## 7. Gestión de tamaño, solapamiento y cohesión

Parámetros reales del módulo:

| Parámetro | Ubicación en código/configuración | Valor por defecto | Efecto sobre los chunks | Riesgo si aumenta | Riesgo si disminuye |
| --- | --- | --- | --- | --- | --- |
| `CHUNK_TARGET_TOKENS` | `src/chunking/chunker.py` | `500` | Umbral usado especialmente para particionar tablas largas por filas. | Tablas con partes más grandes y menos específicas. | Más fragmentos de tabla y más redundancia de cabecera. |
| `CHUNK_MIN_TOKENS` | `src/chunking/chunker.py` | `120` | Umbral para fusionar bloques pequeños. | Más fusiones, posibles chunks menos específicos. | Más chunks cortos con poco contexto. |
| `CHUNK_MAX_TOKENS` | `src/chunking/chunker.py` | `900` | Tamaño máximo antes de dividir bloque. También valida warnings. | Chunks más largos, más contexto pero menor precisión. | Más fragmentación y riesgo de cortar ideas. |
| `CHUNK_OVERLAP_TOKENS` | `src/chunking/chunker.py` | `80` | Solapamiento aproximado en división por ventanas de bloques largos. | Más redundancia y coste de indexación. | Menos continuidad entre partes. |
| `min_chars` de indexadores | `src/indexing/bm25/config.py`, `src/indexing/embeddings/config.py` | `20` | No controla chunking, pero filtra chunks al indexar si son muy cortos. | No aplica directamente. | Puede omitir chunks si el umbral sube en indexación. |

Estos parámetros no se cargan desde `.env` en el código actual; son constantes de módulo. Cambiarlos implica modificar código y regenerar `chunks.json` para que el cambio se refleje.

### Equilibrio técnico

- Granularidad frente a contexto: chunks pequeños favorecen consultas concretas, pero pueden carecer de información suficiente para una respuesta. Chunks grandes aportan contexto, pero pueden mezclar temas.
- Precisión frente a cobertura: al fusionar bloques pequeños, se mejora cobertura contextual; al dividir bloques largos, se mejora precisión.
- Coste de indexación frente a riqueza semántica: más chunks aumentan coste de BM25, embeddings y almacenamiento Chroma. Menos chunks pueden reducir recall.
- Redundancia por solapamiento frente a continuidad: el solapamiento en bloques largos evita pérdida de continuidad, pero introduce texto repetido en índices.

En la implementación real, el solapamiento solo aparece en `_split_large_paragraph()` para bloques generales demasiado largos; no existe un solapamiento global entre todos los chunks consecutivos.

## 8. Preservación de estructura documental

### Encabezados y secciones

Los encabezados Markdown construyen `section_path`. Por ejemplo:

```markdown
# Manual
## Instalación
### Requisitos
```

puede producir:

```json
"section_path": ["Manual", "Instalación", "Requisitos"]
```

Esta ruta se incorpora a `content_for_embedding` y `content_for_bm25`.

### Numeración legal y apartados

Los patrones `LEGAL_SECTION_RE` y `LEGAL_SUBSECTION_RE` reajustan niveles semánticos. Esto intenta que cláusulas, anexos y subapartados legales no queden enterrados con niveles poco útiles para recuperación.

### Tablas

Las tablas Markdown se agrupan como bloques propios. En tablas largas se conserva cabecera en partes sucesivas, lo que reduce el riesgo de recuperar filas sin significado.

### Listas

Las listas simples con bullets se clasifican como `bullet_list`. Si son largas, se dividen por líneas, no por palabras.

### Bloques especiales

`_infer_block_type()` reconoce tipos internos como:

- `faq`
- `legal_clause`
- `legal_subclause`
- `security_measure`
- `bullet_list`
- `definition`
- `metadata_reference`
- `general_text`

Estos tipos no se escriben en `chunks.json`; sirven para decidir fusión, división y tratamiento interno.

### Coherencia semántica y límites de chunk

La estrategia intenta evitar cortes perjudiciales mediante:

- flush al cambiar de encabezado;
- separación de tablas;
- separación de FAQ y cláusulas;
- fusión solo dentro del mismo `section_path`;
- división por párrafos antes que por ventanas;
- repetición de cabecera en tablas largas;
- etiqueta `Parte X de Y` en bloques divididos.

Riesgos:

- Una explicación larga sin párrafos claros puede dividirse por ventanas de palabras.
- Una tabla mal formada por la limpieza puede perder tratamiento especial.
- Una sección demasiado heterogénea puede fusionar bloques pequeños que comparten `section_path` pero no tema exacto.
- No existe comprobación semántica basada en embeddings para validar cohesión.

## 9. Formato de salida y metadatos de los chunks

Estructura raíz real:

```json
{
  "document_id": "doc_abc123",
  "source_file": "documento.pdf",
  "file_hash_sha256": "abc123...",
  "security_level": "D",
  "chunking_version": "1.0",
  "chunking_strategy": "semantic_hierarchical_hybrid",
  "chunks": []
}
```

Ejemplo simplificado de chunk:

```json
{
  "chunk_id": "doc_abc123_c0001",
  "document_id": "doc_abc123",
  "source_file": "documento.pdf",
  "file_hash_sha256": "abc123...",
  "pages": [1],
  "section_path": ["Documento", "Sección"],
  "content": "Texto recuperable del chunk.",
  "content_for_embedding": "Documento: documento.pdf\nSección: Documento > Sección\n\nTexto recuperable del chunk.",
  "content_for_bm25": "documento.pdf Documento Sección\n\nTexto recuperable del chunk.",
  "security_level": "D",
  "security_level_id": 3,
  "token_count": 42,
  "char_count": 128,
  "should_index": true
}
```

| Campo | Generación | Significado | Uso posterior | Impacto de perderlo |
| --- | --- | --- | --- | --- |
| `chunk_id` | `document_id + _cXXXX` en `_block_to_chunks()`. | Identificador único local del chunk. | BM25, Chroma, retrieval, citas. | Se pierde trazabilidad y deduplicación por ID. |
| `document_id` | Metadata plana desde `document_metadata.json` o frontmatter. | Identificador del documento. | Filtros y agrupación. | No se podrían filtrar/agrupar resultados por documento. |
| `source_file` | Metadata plana. | Nombre del PDF origen. | Resultados, BM25, embeddings, fuentes. | Peor trazabilidad de respuesta. |
| `file_hash_sha256` | Metadata plana. | Hash del archivo original. | Auditoría y relación con documento. | Menor reproducibilidad. |
| `pages` | Marcadores `<!-- page: X -->` si existen. | Páginas del bloque. | Fuentes y trazabilidad. | Se pierden referencias por página. |
| `section_path` | Pila de encabezados. | Ruta jerárquica del contenido. | Contexto de embedding/BM25 y respuesta. | Chunks menos interpretables. |
| `content` | Texto final del bloque o parte. | Contenido base recuperable. | Respuesta final y documentos en Chroma. | Se pierde evidencia. |
| `content_for_embedding` | `_embedding_text()`. | Texto enriquecido para embeddings. | `EmbeddingIndexer`. | Embeddings con menos contexto. |
| `content_for_bm25` | `_bm25_text()`. | Texto con documento/sección para búsqueda léxica. | `BM25Indexer`. | BM25 pierde términos contextuales. |
| `security_level` | `_security_values()`. | Nivel A-D. | Filtros y metadata. | Riesgo de pérdida de control de acceso lógico. |
| `security_level_id` | `SECURITY_DETAILS`. | Nivel numérico 0-3. | Filtros Chroma/retrieval. | Filtros de seguridad pueden fallar. |
| `token_count` | `_count_tokens(content)`. | Tamaño aproximado o real según tiktoken. | Estadísticas y validación. | Menor control de tamaños. |
| `char_count` | `len(content)`. | Longitud en caracteres. | Indexadores y análisis. | Menor diagnóstico. |
| `should_index` | Siempre `True` en chunks generados. | Indica si indexadores deben consumirlo. | BM25 y embeddings lo respetan. | No se podría excluir chunks selectivamente. |

No existen en la salida actual campos como `keywords`, `entities`, `content_type`, `parent_id`, `child_ids`, `language`, `created_at` por chunk ni embeddings precomputados.

## 10. Trazabilidad, reproducibilidad y regeneración

La relación entre artefactos se conserva mediante:

```text
PDF original
  -> document_metadata.json
     - document_id
     - source_file
     - original_path
     - output_dir
     - file_hash_sha256
     - security
  -> document_limpio.md
  -> chunks.json
     - document_id
     - source_file
     - file_hash_sha256
     - section_path
     - pages
     - chunk_id
  -> bm25_chunks.json / Chroma metadata
  -> resultados de retrieval
```

Los IDs de chunk son deterministas respecto a:

- `document_id`;
- orden de bloques detectado;
- estrategia de segmentación;
- parámetros de tamaño.

Si cambia el contenido o la segmentación, los números `c0001`, `c0002`, etc. pueden cambiar aunque el `document_id` sea el mismo.

`chunk_document_folder()` no modifica `document_limpio.md`; los tests verifican explícitamente que el limpio permanece igual tras chunking.

### Compatibilidad de artefactos

Si cambia `document_limpio.md`:

- regenerar `chunks.json`;
- reconstruir BM25;
- reconstruir embeddings Chroma;
- repetir retrieval/evaluación si aplica.

Si cambia la estrategia de chunking:

- regenerar todos los `chunks.json` afectados;
- reconstruir índices BM25 y Chroma;
- revisar datasets de evaluación por `expected_chunk_ids`, porque los IDs pueden cambiar.

Si cambian parámetros de tamaño:

- regenerar chunks;
- reconstruir ambos índices;
- revisar métricas de retrieval porque cambia granularidad.

Si cambia el formato de metadatos:

- actualizar `BM25Indexer`, `EmbeddingIndexer`, filtros de retrieval y tests;
- regenerar índices.

Si cambia `chunk_id`:

- actualizar cualquier dataset que use `expected_chunk_ids`;
- reconstruir Chroma, porque usa `chunk_id` como ID de vector.

## 11. Configuración y ejecución

### Requisitos previos

Antes de ejecutar chunking debe existir:

```text
outputs/NombreDocumento/document_limpio.md
outputs/NombreDocumento/document_metadata.json
```

Estos artefactos se generan con:

```bash
python -m src.cli process-file "PDFs/documento.pdf"
```

El chunking no requiere `OPENAI_API_KEY`. En `src.cli`, `load_settings()` se llama con `require_api_key=False` para los comandos `chunk-file` y `chunk-all`.

### Variables de entorno relevantes

El chunking usa `OUTPUT_DIR` de forma indirecta para `chunk-all`, porque `src.cli` carga `settings.output_dir`.

No existen variables `.env` para `CHUNK_TARGET_TOKENS`, `CHUNK_MIN_TOKENS`, `CHUNK_MAX_TOKENS` ni `CHUNK_OVERLAP_TOKENS`.

### Ejecución individual

```bash
python -m src.cli chunk-file "outputs/NombreDocumento"
```

Forzar regeneración si ya existe `chunks.json`:

```bash
python -m src.cli chunk-file "outputs/NombreDocumento" --force
```

Salida CLI:

- Si genera chunks: `[DONE] Chunks generados: N -> ruta/chunks.json`
- Si ya existe y no hay `--force`: `[SKIP] chunks.json ya existe: ruta/chunks.json`

### Ejecución por lote

```bash
python -m src.cli chunk-all
python -m src.cli chunk-all --force
```

`chunk_all_documents()` recorre subcarpetas de `OUTPUT_DIR` y procesa solo aquellas que contienen `document_limpio.md` y `document_metadata.json`.

Salida CLI:

```text
[DONE] Documentos chunked: <generados>. Saltados: <skipped>.
```

### Pipeline

```bash
python -m src.cli pipeline
python -m src.cli pipeline --force
```

El pipeline ejecuta:

```text
process-all -> chunk-all -> BM25 salvo --skip-bm25 -> embeddings solo si --build-embeddings
```

### Validación o inspección

No existe una CLI específica de validación de chunks. Las comprobaciones disponibles son:

```bash
python -m unittest discover -s tests -p test_chunking.py
python -m compileall src tests
```

También se puede inspeccionar manualmente:

```text
outputs/NombreDocumento/chunks.json
outputs/NombreDocumento/document_metadata.json
```

## 12. Decisiones técnicas y justificación

| Decisión implementada | Evidencia en código | Problema que resuelve | Ventajas | Limitaciones o riesgos | Impacto en el RAG |
| --- | --- | --- | --- | --- | --- |
| Usar `document_limpio.md` como entrada | `chunk_document_folder()` busca ese archivo. | Evita chunkear raw con ruido. | Entrada más estructurada para recuperación. | Depende de calidad de limpieza. | Mejora contexto y reduce ruido indexado. |
| Mantener todo el chunking en `chunker.py` | `src/chunking/` solo expone `chunker.py`. | Reduce dispersión de lógica. | Sencillez de mantenimiento inicial. | Archivo monolítico si crece. | Facilita trazabilidad de estrategia actual. |
| Parsear Markdown por encabezados | `_parse_markdown()`, `HEADING_RE`, `section_stack`. | Preservar estructura del documento. | Genera `section_path`. | Requiere Markdown limpio correcto. | Mejora BM25, embeddings y fuentes. |
| Detectar patrones legales y FAQ | `LEGAL_SECTION_RE`, `LEGAL_SUBSECTION_RE`, `FAQ_RE`. | Documentos corporativos incluyen cláusulas y preguntas. | Mejora separación de bloques normativos. | Regex incompletas o dependientes de codificación. | Evita mezclar cláusulas o FAQs con texto cercano. |
| Fusión de bloques pequeños | `_merge_small_blocks()` y `_build_chunks()`. | Evitar chunks con poco contexto. | Mejora utilidad semántica. | Puede unir contenido cercano no idéntico. | Mejora embeddings, puede reducir precisión en algunos casos. |
| División diferenciada por tipo | `_split_block()`. | Evitar un único corte mecánico. | Tablas, listas y texto general se tratan distinto. | Tipos dependen de heurísticas. | Reduce pérdida de estructura. |
| Repetir cabecera en tablas largas | `_split_table()`. | Filas sin cabecera pierden significado. | Chunks de tabla más interpretables. | Aumenta redundancia. | Mejora recuperación de filas. |
| Añadir `Parte X de Y` | `_block_to_chunks()`. | Indicar que un bloque fue dividido. | Ayuda a interpretar fragmentos largos. | No enlaza formalmente partes entre sí. | Mejora comprensión en generación. |
| Crear `content_for_embedding` | `_embedding_text()`. | Embeddings necesitan contexto documental. | Añade documento y sección. | Aumenta longitud vectorizada. | Mejora representación semántica contextual. |
| Crear `content_for_bm25` | `_bm25_text()`. | BM25 se beneficia de términos de sección/documento. | Mejora coincidencia léxica contextual. | Puede favorecer coincidencias por título. | Aumenta recuperabilidad por nombres/secciones. |
| Actualizar metadata | `_update_metadata()`. | Registrar estado de chunking. | Auditoría y diagnóstico. | Sobrescribe sección `chunking`. | Facilita reproducibilidad. |
| Omitir regeneración si existe `chunks.json` | `chunk_document_folder()` con `force=False`. | Evitar sobrescritura accidental. | Seguridad operativa. | Puede dejar chunks desactualizados si cambió el limpio. | Requiere usar `--force` conscientemente. |

## 13. Robustez, errores y casos límite

### Archivos inexistentes

Si falta `document_limpio.md`, se lanza `FileNotFoundError` con mensaje accionable que sugiere ejecutar `process-file`. Si falta `document_metadata.json`, se lanza `FileNotFoundError` con la ruta.

Fallo prevenido:

- Ejecutar chunking sobre una carpeta incompleta.

### Control de sobrescritura

Si existe `chunks.json` y no se usa `--force`, se devuelve `ChunkingResult(skipped=True)`.

Fallo prevenido:

- Sobrescribir artefactos que pueden estar ya indexados.

### Codificación

El código lee `document_limpio.md` y `document_metadata.json` con `utf-8-sig`, lo que tolera BOM UTF-8.

### Frontmatter opcional

`_parse_frontmatter()` tolera documentos sin frontmatter. Si existe, parsea pares simples `clave: valor`.

Limitación:

- No implementa parser YAML completo.

### Chunks vacíos o títulos aislados

`flush()` evita bloques vacíos y `_is_title_only()` filtra líneas que parecen solo título. `_block_to_chunks()` evita contenidos vacíos o `_title_only()`.

Fallo prevenido:

- Generar chunks sin contenido útil.

### Chunks demasiado largos

Si un chunk supera `CHUNK_MAX_TOKENS`, `_validate_chunks()` añade warning. `_block_to_chunks()` también registra warning si el token count supera el máximo.

Fallo prevenido:

- Que el problema pase inadvertido. No obstante, no bloquea la generación.

### Tokens críticos

`_validate_chunks()` extrae tokens críticos del Markdown fuente y del contenido de chunks. Si faltan, añade warning con hasta 20 tokens.

Fallo prevenido:

- Pérdida no detectada de valores potencialmente relevantes.

Limitación:

- Es una validación de warning, no bloqueante.
- La normalización puede producir falsos positivos, especialmente con mojibake o cambios de formato.

### JSON de metadata

`chunk_document_folder()` usa `json.loads()` sobre `document_metadata.json`. Si está mal formado, fallará con excepción. No hay recuperación automática de metadata corrupta en esta fase.

### Limitaciones actuales

- La estrategia es heurística y basada en regex; no usa embeddings ni modelos para decidir límites.
- No hay parent-child retrieval real ni IDs de padre/hijo.
- No existe una fase de evaluación automática de calidad de chunks.
- Los parámetros de tamaño no son configurables por `.env`.
- La estimación de tokens usa `tiktoken` si está disponible, pero `tiktoken` no aparece en `requirements.txt`; si no está, usa fallback heurístico por regex.
- El solapamiento solo se aplica en división de párrafos largos, no entre todos los chunks.
- Las páginas dependen de que `document_limpio.md` conserve marcadores `<!-- page: X -->`.
- Tablas complejas no Markdown no reciben tratamiento especial.
- No hay deduplicación global de chunks duplicados.
- Si el documento limpio tiene mala estructura, el chunking hereda ese problema.

## 14. Relación con indexación y retrieval

### BM25

`src/indexing/bm25/builder.py` carga `chunks.json` y usa por defecto:

```python
field_used = "content_for_bm25"
```

`content_for_bm25` incluye:

```text
source_file + section_path + content
```

Esto afecta a BM25 porque añade términos de documento y sección al texto tokenizado. Si el chunking pierde `section_path`, BM25 seguirá usando `content`, pero con menos contexto.

El indexador respeta:

- `should_index`;
- `chunk_id`;
- `document_id`;
- `source_file`;
- `pages`;
- `section_path`;
- `security_level`;
- `security_level_id`;
- `chunking_version`.

### Embeddings y Chroma

`src/indexing/embeddings/chunk_loader.py` usa por defecto:

```python
field_used = "content_for_embedding"
```

Este campo incluye:

```text
Documento: ...
Sección: ...

contenido
```

El vector almacenado en Chroma usa `chunk_id` como ID y guarda metadatos serializados para filtros y trazabilidad. Si el chunk es demasiado corto o carece de contexto, el embedding puede representar mal su intención semántica. Si es demasiado largo, puede mezclar varias ideas.

### Retrieval híbrido y RRF

`HybridRetriever` fusiona resultados BM25 y embeddings con `fuse_rankings()`. La calidad de los chunks condiciona:

- qué fragmentos entran en cada ranking;
- si BM25 y embeddings coinciden en el mismo `chunk_id`;
- qué candidatos llegan al reranker;
- qué fuente final recibe el LLM.

RRF utiliza `chunk_id` para fusionar coincidencias de ambos retrievers. Por tanto, IDs estables y coherentes son esenciales.

### Reranking

El reranker local recibe pares `(query, chunk_text)`. En `reranker.py`, `_chunk_text()` construye texto con:

- documento;
- sección;
- contenido.

Por ello, `source_file`, `section_path` y `content` generados por chunking influyen directamente en el reranking.

### Generación y citas

`src/generation/ollama/context.py` construye fuentes `[S1]`, `[S2]`, etc. usando:

- `chunk_id`;
- `document_id`;
- `source_file`;
- `pages`;
- `section_path`;
- `rank`;
- `score`;
- `content`.

Si el chunking no conserva estos campos, la respuesta final pierde capacidad de citar y justificar.

### Impacto general de decisiones de chunking

- Precisión: chunks más específicos pueden mejorar coincidencias exactas.
- Recall: chunks con suficiente contexto reducen pérdida de información.
- Diversidad: demasiada fusión puede reducir diversidad de resultados.
- Redundancia: solapamiento y cabeceras repetidas aumentan duplicación.
- Coste: más chunks implican más embeddings y mayor índice.
- Calidad de respuesta: el LLM solo puede argumentar con el contenido recuperado; un chunk incompleto limita la respuesta.

No hay evidencia experimental en el repositorio que cuantifique estas relaciones.

## 15. Recomendaciones de evolución futura

| Recomendación | Problema que aborda | Módulo afectado | Beneficio esperado | Riesgo o coste | Prioridad | Criterio de validación |
| --- | --- | --- | --- | --- | --- | --- |
| Hacer configurables los parámetros de chunking | Ajustar tamaño sin editar código. | `src/chunking/chunker.py`, `src/config.py`, `.env.example`. | Experimentación más segura. | Riesgo de configuraciones inconsistentes. | Media | Tests parametrizados y comparación de stats. |
| Añadir evaluación automática de chunks | No hay métrica de calidad de segmentación. | `tests/`, posible `data/evaluation/`. | Medir impacto en retrieval. | Requiere ground truth. | Alta | Dataset con preguntas y chunks esperados. |
| Validación estructural previa a indexación | Warnings actuales no bloquean casos graves. | `chunker.py`, indexadores. | Detectar `section_path` vacío, chunks enormes o metadata incompleta. | Falsos positivos. | Media | Tests con documentos malformados. |
| Parent-child retrieval real | No hay contexto padre formal. | `chunking`, `retrieval`. | Recuperar fragmentos finos con expansión contextual. | Cambia formato e indexación. | Media | Comparar retrieval con y sin expansión. |
| Segmentación adaptativa por tipo documental | Contratos, manuales y tablas tienen estructuras distintas. | `chunker.py`, metadata. | Mejor ajuste por dominio documental. | Complejidad y reglas adicionales. | Baja | Evaluación por familia documental. |
| Mejor tratamiento de tablas no Markdown | Tablas destruidas se tratan como texto general. | Limpieza y chunking. | Menos pérdida de relaciones columna-fila. | Requiere detección más compleja. | Media | Casos de prueba con tablas complejas. |
| Deduplicación de chunks similares | Ruido o repetición puede generar chunks redundantes. | `chunker.py` o indexadores. | Menor coste y resultados menos repetidos. | Puede eliminar contenido legítimo repetido. | Baja | Revisión manual y métricas de duplicado. |
| Versionado de chunks | Cambios de estrategia pueden invalidar IDs. | `chunker.py`, metadata. | Mayor reproducibilidad. | Cambia contratos y rutas. | Media | Poder mantener dos versiones indexables. |

Estas recomendaciones son propuestas; no están implementadas como funcionalidades completas en el código actual.

## 16. Conclusión

El chunking es la fase que convierte el documento limpio en unidades efectivas de recuperación. En este proyecto, su diseño se basa en una estrategia jerárquica e híbrida de reglas: analiza Markdown, conserva rutas de sección, detecta estructuras especiales, fusiona bloques pequeños, divide bloques grandes y genera representaciones diferenciadas para BM25 y embeddings.

Las garantías principales que aporta son:

- contrato estable `chunks.json`;
- trazabilidad mediante documento, hash, sección y páginas cuando existen;
- herencia de seguridad;
- campos específicos para indexación léxica y vectorial;
- actualización de metadata del documento;
- control operativo de sobrescritura mediante `--force`.

Los riesgos que intenta mitigar son la fragmentación excesiva, los chunks sin contexto, la pérdida de estructura documental y la indexación de unidades demasiado grandes. Sus principales limitaciones derivan de su naturaleza heurística: depende de la calidad del documento limpio, no usa modelos semánticos para decidir límites y no implementa parent-child retrieval.

Para mantener compatibilidad con BM25, embeddings, retrieval híbrido y generación, cualquier cambio en `chunks.json`, en los identificadores, en `content_for_bm25`, en `content_for_embedding` o en metadatos de seguridad debe acompañarse de actualización de consumidores, tests y regeneración de índices.
