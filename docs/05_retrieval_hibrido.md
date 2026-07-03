# 05. Retrieval híbrido

## 1. Introducción

El retrieval híbrido es la fase que transforma una consulta del usuario en un conjunto ordenado de chunks documentales candidatos para responder. En un sistema RAG, esta etapa es crítica porque el LLM no consulta directamente los PDFs, el Markdown limpio ni los índices internos: recibe un contexto construido a partir de fragmentos recuperados. Si el retrieval selecciona contenido incompleto, irrelevante o mal filtrado, la generación posterior queda condicionada por esa evidencia.

En este proyecto, el retrieval híbrido combina dos recuperadores independientes: BM25 y embeddings. BM25 aporta recuperación léxica sobre términos exactos, referencias, siglas, códigos, nombres de documentos y expresiones técnicas. La búsqueda vectorial aporta recuperación semántica mediante embeddings OpenAI persistidos en ChromaDB. El módulo híbrido no sustituye a esos índices, sino que los orquesta, aplica filtros, fusiona rankings mediante Reciprocal Rank Fusion (RRF), y opcionalmente rerankea los candidatos mediante Jina API.

La fase se ubica después de la indexación BM25 y vectorial, y antes de la generación con Ollama. Su salida mantiene trazabilidad hacia `chunk_id`, documento, páginas, sección, puntuaciones y metadatos, de modo que el generador pueda construir un contexto con fuentes citables.

## 2. Objetivos funcionales de la fase

Los objetivos implementados son:

| Objetivo funcional | Evidencia | Problema que resuelve |
| ------------------ | --------- | --------------------- |
| Ejecutar recuperación léxica y semántica | `HybridRetriever.search`, `_safe_search` | Evita depender de una única señal de relevancia. |
| Fusionar rankings heterogéneos | `fuse_rankings` | Evita sumar scores BM25 y vectoriales que no comparten escala. |
| Deduplicar candidatos por chunk | `fuse_rankings`, clave `chunk_id` | Evita que el mismo chunk aparezca dos veces si lo devuelven ambos recuperadores. |
| Aplicar filtros por metadatos | `pre_filters`, `add_security_pre_filter`, `apply_post_filters` | Restringe resultados por documento, fuente, versión o seguridad. |
| Rerankear candidatos fusionados | `JinaReranker`, `HybridRetriever.search` | Reordena candidatos mediante la API remota de Jina. |
| Preservar trazabilidad | `fusion`, `rerank`, metadatos heredados | Permite auditar de dónde procede cada resultado. |
| Permitir ejecución parcial si se configura | `allow_partial` en `_safe_search` | Puede devolver resultados de una fuente si la otra falla. |
| Exponer CLI operativa | `src/retrieval/hybrid/cli.py` | Permite buscar, comparar, evaluar, ejecutar batch y generar respuestas. |
| Proporcionar resultados a generación | `_run_answer`, `OllamaRAGGenerator.answer` | Conecta retrieval con contexto argumentado para Ollama. |

No se ha identificado análisis avanzado de intención, reescritura de consultas, expansión semántica de queries, detección automática de artículos o parent-child retrieval en el código actual.

## 3. Ubicación dentro de la arquitectura global

El flujo implementado es:

```text
Consulta del usuario
    ↓
strip() y validación de query no vacía en HybridRetriever.search
    ↓
Construcción de filtros CLI/configurados
    ↓
Prefiltros admitidos + filtro de seguridad máximo
    ↓
Búsqueda BM25 ───────────────────┐
                                 ├── RRF por chunk_id
Búsqueda vectorial Chroma ───────┘
    ↓
Postfiltrado por metadatos y seguridad
    ↓
Reranking BGE, si está activado
    ↓
Resultados finales trazables
    ↓
Contexto para generación Ollama, si se usa answer/answer-chat
```

Entradas principales:

| Entrada | Origen | Uso |
| ------- | ------ | --- |
| `query` | CLI o llamada a `HybridRetriever.search` | Texto de búsqueda para BM25, embeddings y reranker. |
| Índice BM25 | `data/indexes/bm25` por defecto | Recuperación léxica. |
| Colección Chroma | `data/indexes/chroma`, `rag_chunks_openai` por defecto | Recuperación semántica. |
| Filtros | CLI o API interna | Restricción por metadatos. |
| Parámetros `top_k`, RRF y reranking | `.env`, CLI o constructor | Controlan candidatos, fusión y selección final. |

La salida de retrieval es una lista de diccionarios con contenido, metadatos, score y trazas de fusión o reranking. La generación con Ollama consume esos resultados; por tanto, cualquier cambio en IDs, campos de score, metadatos o contenido debe coordinarse con `src/generation/ollama/context.py`.

## 4. Fundamento teórico del retrieval híbrido

La recuperación léxica y la recuperación semántica optimizan señales distintas. BM25 puntúa documentos en función de coincidencias de términos, frecuencia y rareza relativa. Los embeddings comparan vectores y permiten recuperar textos semánticamente próximos aunque no compartan palabras exactas.

Un sistema híbrido busca combinar ambas señales. Puede hacerlo fusionando puntuaciones, normalizando escalas o fusionando posiciones. Este proyecto usa fusión de rankings, no suma directa de puntuaciones. La diferencia es importante: un score BM25 y un score vectorial no significan lo mismo ni tienen la misma escala. Fusionar por posición reduce la dependencia de calibrar scores heterogéneos.

Reranking es una etapa posterior que reevalúa un conjunto reducido de candidatos. A diferencia del retrieval inicial, que suele priorizar rapidez y cobertura, el reranker puede aplicar un modelo más costoso sobre pares query-documento para refinar el orden final. En este proyecto, el reranking opera después de RRF y antes de devolver los resultados finales.

No se deben interpretar estas técnicas como garantía de factualidad. Solo mejoran o refinan la selección de contexto; la respuesta final sigue dependiendo de que los chunks recuperados contengan evidencia suficiente y de que el generador respete el contexto.

## 5. Organización del código y responsabilidades

| Componente | Ruta | Responsabilidad | Entrada | Salida | Dependencias |
| ---------- | ---- | --------------- | ------- | ------ | ------------ |
| Paquete híbrido | `src/retrieval/hybrid/__init__.py` | Exporta `HybridRetriever`, rerankers y RRF. | Módulos internos. | API pública del paquete. | `retriever.py`, `reranker.py`, `rrf.py`. |
| Configuración | `src/retrieval/hybrid/config.py` | Define top-k, RRF, pesos y reranker. | `.env` y valores por defecto. | `HybridRetrievalConfig`. | `dotenv`, `os`. |
| Orquestador | `src/retrieval/hybrid/retriever.py` | Ejecuta BM25, embeddings, RRF, filtros, reranking y diagnósticos. | Query, índices, filtros. | Lista de resultados híbridos. | BM25, embeddings, filtros, RRF, reranker. |
| Filtros | `src/retrieval/hybrid/filters.py` | Construye prefiltros y postfiltros. | Metadatos y límites de seguridad. | Resultados filtrados. | Ninguna externa. |
| RRF | `src/retrieval/hybrid/rrf.py` | Fusiona rankings por `chunk_id`. | Listas BM25/embedding. | Ranking `hybrid_rrf`. | Ninguna externa. |
| Reranker | `src/retrieval/hybrid/reranker.py` | Reordena candidatos con Jina API o con el reranker determinista de pruebas. | Query y resultados fusionados. | Ranking rerankeado. | API HTTPS de Jina; tokenizer BM25 solo para el reranker determinista. |
| Diagnóstico | `src/retrieval/hybrid/diagnostics.py` | Calcula hit@k, MRR y comparativas por modo. | Dataset y función de búsqueda. | Métricas JSON. | `json`. |
| Formateo | `src/retrieval/hybrid/formatter.py` | Genera salida JSON, pretty, chunks y compare. | Resultados. | Texto o JSON serializado. | `json`. |
| Esquemas | `src/retrieval/hybrid/schemas.py` | Define diagnósticos de recuperación. | Conteos y timings. | `RetrievalDiagnostics`. | `dataclasses`. |
| CLI | `src/retrieval/hybrid/cli.py` | Expone `search`, `chat`, `batch`, `compare`, `eval`, `answer`, `answer-chat`. | Argumentos CLI. | Resultados o respuestas. | Retrieval híbrido y Ollama. |

Componentes externos consumidos:

| Componente | Ruta | Papel en retrieval híbrido |
| ---------- | ---- | -------------------------- |
| BM25 | `src/indexing/bm25/retriever.py` | Devuelve candidatos `retriever="bm25"`. |
| Embeddings | `src/indexing/embeddings/retriever.py` | Devuelve candidatos `retriever="embedding"`. |
| Generación | `src/generation/ollama/` | Consume resultados finales para construir evidencia y respuesta. |


## 6. Modelo de consulta y análisis previo

La consulta entra como string. En la CLI, los comandos `search`, `compare`, `answer` y `eval` reciben `--query` o un dataset/archivo con queries. En `HybridRetriever.search`, la query se normaliza únicamente con `strip()` y se valida que no quede vacía:

```python
query = query.strip()
if not query:
    raise ValueError("La query no puede estar vacia.")
```

No se ha identificado:

| Mecanismo | Estado |
| --------- | ------ |
| Reescritura de consulta con LLM | No implementada. |
| Expansión de sinónimos | No implementada. |
| Extracción automática de artículos/secciones | No implementada. |
| Detección de intención | No implementada. |
| Resolución automática de nombres de documentos | No implementada. |
| Query routing por tipo de pregunta | No implementado. |

Los filtros se generan a partir de argumentos explícitos de CLI:

```text
--document-id
--source-file
--chunking-version
--max-security-level
```

La ventaja de este diseño es que el comportamiento es predecible y trazable. La limitación es que el sistema no infiere filtros por sí mismo: si una pregunta menciona un documento o sección, esa mención se procesa como texto de consulta, salvo que el usuario proporcione filtros explícitos.

## 7. Recuperación léxica BM25 dentro del flujo híbrido

`HybridRetriever.__init__` carga BM25 mediante:

```python
self.bm25 = BM25Retriever.load(self.config.bm25_index_path)
```

Durante la búsqueda, `_safe_search("bm25", ...)` invoca:

```python
self.bm25.search(query, top_k=self.config.bm25_top_k, filters=filters)
```

El valor por defecto de `bm25_top_k` se lee de `HYBRID_BM25_TOP_K`, con valor por defecto `40`. Los filtros enviados a BM25 son los prefiltros admitidos, incluyendo el filtro de seguridad máximo cuando se proporciona.

BM25 devuelve resultados con:

```text
chunk_id, document_id, source_file, content, score, rank, retriever="bm25", metadata
```

Dentro del flujo híbrido, BM25 es relevante porque puede recuperar chunks que contienen términos literales importantes: nombres de productos, artículos, códigos, versiones, cláusulas, referencias jurídicas o expresiones técnicas. Si no devuelve resultados, la lista BM25 llega vacía a RRF; el sistema puede seguir con resultados vectoriales si esa fuente sí devuelve candidatos.

Si BM25 falla con una excepción, `_safe_search` registra una advertencia en `diagnostics.warnings`. Si `allow_partial=False`, el error se propaga. Si `allow_partial=True`, devuelve una lista vacía para esa fuente y continúa.

## 8. Recuperación semántica vectorial dentro del flujo híbrido

`HybridRetriever.__init__` construye la configuración de embeddings con la ruta Chroma y colección indicadas:

```python
embedding_config = load_embedding_config(
    persist_dir=self.config.chroma_persist_dir,
    collection_name=self.config.chroma_collection,
)
self.embedding = EmbeddingRetriever(embedding_config)
```

Durante la búsqueda, `_safe_search("embedding", ...)` invoca:

```python
self.embedding.search(query, top_k=self.config.embedding_top_k, filters=filters)
```

El valor por defecto de `embedding_top_k` se lee de `HYBRID_EMBEDDING_TOP_K`, con valor por defecto `40`. El recuperador vectorial genera el embedding de la query con OpenAI y consulta Chroma. La colección se configuró en la indexación con espacio coseno; el resultado vectorial transforma distancias en score mediante `1/(1+distance)`.

Los resultados tienen la misma estructura común que BM25, pero con `retriever="embedding"` y metadatos adicionales de modelo/dimensiones cuando están disponibles.

La recuperación semántica es útil para consultas expresadas con lenguaje diferente al texto del documento, paráfrasis y relaciones conceptuales. Su limitación dentro del flujo híbrido es que puede recuperar fragmentos relacionados pero no suficientemente específicos; por eso se fusiona con BM25 y puede pasar por reranking.

## 9. Filtros estructurales y metadatos

Los filtros implementados son explícitos y limitados.

| Filtro | Origen del valor | Momento de aplicación | Efecto sobre recuperación | Riesgo o limitación |
| ------ | ---------------- | --------------------- | ------------------------- | ------------------- |
| `document_id` | CLI `--document-id` o llamada interna | Prefiltro a BM25/embeddings y postfiltro | Restringe a un documento lógico. | Si es incorrecto, puede eliminar resultados relevantes. |
| `source_file` | CLI `--source-file` o llamada interna | Prefiltro y postfiltro | Restringe a un archivo fuente. | Requiere coincidencia exacta con metadatos. |
| `chunking_version` | CLI `--chunking-version` o llamada interna | Prefiltro y postfiltro | Evita mezclar versiones de chunking. | Puede dejar sin resultados si el índice tiene otra versión. |
| `security_level_id` | Generado por `add_security_pre_filter` a partir de `max_security_level` | Prefiltro y postfiltro | Limita resultados por nivel máximo de seguridad. | Depende de que el metadato exista y sea correcto. |
| `max_security_level` | CLI `--max-security-level` | Se transforma en lista de `security_level_id` y se valida postfiltro | Excluye niveles superiores y resultados sin nivel conocido. | No equivale a un sistema completo de permisos de usuario. |

`SUPPORTED_FILTERS` contiene:

```python
{"document_id", "source_file", "security_level_id", "chunking_version"}
```

`pre_filters` elimina filtros no soportados o con valor `None`. `add_security_pre_filter` convierte `max_security_level=3` en `security_level_id=[0, 1, 2, 3]`. `apply_post_filters` vuelve a comprobar los resultados fusionados y descarta resultados con `security_level_id` ausente o superior al máximo.

No hay filtros implementados por artículo, capítulo, título, idioma, departamento, fecha o tipo documental.

## 10. Fusión de resultados

La fusión se implementa en `src/retrieval/hybrid/rrf.py` mediante `fuse_rankings`. El mecanismo real es Reciprocal Rank Fusion. No se normalizan scores BM25 ni scores vectoriales, y no se suman puntuaciones crudas.

El algoritmo recibe una lista de rankings, un diccionario de pesos por recuperador, `rrf_k` y `final_top_k`. Agrupa resultados por `chunk_id`, acumula contribuciones RRF y conserva trazabilidad de la posición y puntuación original de cada recuperador.

### Reciprocal Rank Fusion

La contribución usada por el código es:

```text
contribution = weight(retriever) / (rrf_k + rank)
```

Para cada chunk:

```text
score_RRF(chunk) = Σ weight(r) / (rrf_k + rank_r(chunk))
```

Donde `r` recorre los recuperadores en los que aparece el chunk. Si un chunk aparece solo en BM25 o solo en embeddings, recibe una única contribución. Si aparece en ambos, acumula dos contribuciones y puede subir en el ranking final.

Parámetros:

| Parámetro | Ubicación | Valor por defecto |
| --------- | --------- | ----------------- |
| `rrf_k` | `HYBRID_RRF_K`, `HybridRetrievalConfig.rrf_k`, CLI `--rrf-k` | `60` |
| `bm25_weight` | `HybridRetrievalConfig.bm25_weight`, CLI `--bm25-weight` | `1.0` |
| `embedding_weight` | `HybridRetrievalConfig.embedding_weight`, CLI `--embedding-weight` | `1.0` |
| `final_top_k` | `HYBRID_FINAL_TOP_K`, CLI `--final-top-k` | `10` |

Ejemplo simplificado:

```text
BM25:
1. A
2. C
3. D

Embeddings:
1. C
2. B
3. E

RRF:
C acumula contribución BM25 rank 2 + embedding rank 1
A solo acumula BM25 rank 1
B solo acumula embedding rank 2
```

RRF es adecuado aquí porque BM25 y embeddings producen scores heterogéneos. Su limitación es que depende del orden inicial de cada recuperador y de los valores de `top_k`: si un chunk relevante no entra en ninguna lista inicial, RRF no puede recuperarlo.

La deduplicación entre fuentes se produce por `chunk_id`. No hay deduplicación por texto similar ni diversificación por documento.

## 11. Reranking y selección de candidatos

El reranking está implementado y activado por defecto mediante `RERANK_ENABLED=True`. En `HybridRetriever.search`, si el reranker está activo:

```python
fusion_top_k = max(final_top_k, rerank_candidate_k)
fused = fuse_rankings(..., final_top_k=fusion_top_k)
fused = self.reranker.rerank(query, fused, rerank_top_k)
```

Valores por defecto:

| Parámetro | Valor por defecto | Origen |
| --------- | ----------------- | ------ |
| `JINA_API_KEY` | Sin valor por defecto | `.env`; obligatoria si el reranking está activo |
| `RERANKER_MODEL` | `jina-reranker-v3` | `src/retrieval/hybrid/config.py` |
| `RERANKER_API_URL` | `https://api.jina.ai/v1/rerank` | `.env`/config |
| `RERANKER_TIMEOUT_SECONDS` | `60` | `.env`/config |
| `RERANK_CANDIDATE_K` | `30` | `.env`/config |
| `RERANK_TOP_K` | `6` | `.env`/config |
El reranker principal es `JinaReranker`. Envía la consulta y los textos candidatos a `POST /v1/rerank` con autenticación Bearer. Construye los documentos enviados a partir de:

```python
(query, _chunk_text(result))
```

`_chunk_text` incluye documento, sección y contenido del chunk. La API devuelve `index` y `relevance_score`; el cliente valida ambos campos, recompone los candidatos originales y conserva sus metadatos y trazas RRF.

El resultado rerankeado cambia:

| Campo | Cambio |
| ----- | ------ |
| `retriever` | Pasa a `hybrid_rrf_reranked`. |
| `score` | Pasa a ser `reranker_score`. |
| `rrf_score` | Conserva el score RRF anterior. |
| `bm25_rank`, `embedding_rank` | Se copian desde `fusion`. |
| `bm25_score`, `embedding_score` | Se copian desde `fusion`. |
| `rerank` | Añade método, rank original, score original, RRF y score de reranker. |

También existe `DeterministicReranker`, usado en tests y diagnósticos offline. No es el reranker por defecto del flujo CLI.

### Selección de contexto para generación

El retrieval híbrido devuelve la lista final. Si el comando es `answer` o `answer-chat`, esa lista se entrega a `OllamaRAGGenerator.answer`. La construcción de contexto ocurre en `src/generation/ollama/context.py`:

| Criterio | Implementación |
| -------- | -------------- |
| Orden | Respeta el orden de resultados recibidos. |
| Chunks vacíos | Se omiten. |
| Límite por chunk | `_trim` usa `RAG_MAX_CHUNK_CHARS`, por defecto `2600`. |
| Límite total | `RAG_MAX_CONTEXT_CHARS`, por defecto `18000`. |
| Fuentes | Etiquetas `S1`, `S2`, etc. |
| Metadatos usados | `chunk_id`, `source_file`, `pages`, `section_path`, `rank`, `score`. |
| Expansión parent-child | No implementada. |

No hay una selección adicional por diversidad o cobertura documental después del reranking. El contexto se construye con los resultados finales hasta agotar presupuesto de caracteres.

## 12. Deduplicación, diversidad y cobertura

Mecanismos reales:

| Mecanismo | Implementación | Efecto | Limitación |
| --------- | -------------- | ------ | ---------- |
| Deduplicación por `chunk_id` | `fused.setdefault(chunk_id, _base_result(result))` | Unifica el mismo chunk recuperado por BM25 y embeddings. | No detecta duplicados textuales con IDs distintos. |
| Preferencia de payload | `_prefer_result` favorece resultado embedding si tiene contenido al menos igual de largo. | Conserva un único contenido/metadatos para el chunk fusionado. | No evalúa calidad semántica del payload. |
| `final_top_k` | `fuse_rankings` corta la lista fusionada. | Limita tamaño de salida. | Puede excluir chunks relevantes fuera del corte. |
| `rerank_top_k` | `JinaReranker.rerank` limita `top_n` y la salida. | Reduce contexto final y consumo de respuesta. | Depende de que el candidato relevante llegara al reranker. |

No hay MMR, diversificación por documento, límite por fuente, agrupación de chunks consecutivos, deduplicación por similitud, ni expansión de contexto padre-hijo.

La cobertura depende de `bm25_top_k`, `embedding_top_k` y `rerank_candidate_k`. Si estos valores son demasiado bajos, un chunk relevante puede no llegar a RRF o reranking. Si son demasiado altos, aumenta coste y riesgo de ruido.

## 13. Modelo de resultados y trazabilidad

Ejemplo simplificado de resultado fusionado y rerankeado:

```json
{
  "chunk_id": "documento_corporativo_c0007",
  "document_id": "documento_corporativo",
  "source_file": "documento_corporativo.pdf",
  "content": "Texto del fragmento recuperado...",
  "score": 0.91,
  "rank": 1,
  "retriever": "hybrid_rrf_reranked",
  "metadata": {
    "pages": [3],
    "section_path": ["Contrato", "Renovación"],
    "security_level": "D",
    "security_level_id": 3,
    "chunking_version": "1.0"
  },
  "fusion": {
    "rrf_score": 0.0325,
    "matched_retrievers": ["bm25", "embedding"],
    "bm25_rank": 2,
    "bm25_score": 12.4,
    "embedding_rank": 1,
    "embedding_score": 0.82
  },
  "rrf_score": 0.0325,
  "bm25_rank": 2,
  "embedding_rank": 1,
  "bm25_score": 12.4,
  "embedding_score": 0.82,
  "reranker_score": 0.91,
  "rerank": {
    "method": "jina:jina-reranker-v3",
    "original_rank": 1,
    "original_score": 0.0325,
    "rrf_score": 0.0325,
    "reranker_score": 0.91
  }
}
```

Campos principales:

| Campo | Generación | Consumo posterior | Impacto si se pierde |
| ----- | ---------- | ----------------- | -------------------- |
| `chunk_id` | Índices BM25/Chroma | RRF, generación, auditoría | Se pierde deduplicación y trazabilidad. |
| `document_id` | Chunk original | Filtros y salida | Se pierde relación documental lógica. |
| `source_file` | Chunk original | Filtros, contexto Ollama, fuentes | Se pierde fuente visible. |
| `content` | Resultado BM25/embedding | Reranker y generación | No se puede construir contexto. |
| `score` | RRF o reranker | Ordenación y salida | Se pierde señal de ranking final. |
| `rank` | Ranking final | Formateo y fuentes | Se pierde posición del resultado. |
| `retriever` | RRF/reranker | Diagnóstico | No se distingue etapa de procedencia. |
| `metadata.pages` | Chunk | Contexto y fuentes | Se pierde referencia a páginas. |
| `metadata.section_path` | Chunk | Reranker/contexto | Se pierde jerarquía. |
| `metadata.security_level_id` | Chunk | Filtros de seguridad | No se puede aplicar control por nivel. |
| `fusion` | RRF | Depuración, compare, reranker | Se pierde explicación de fusión. |
| `rerank` | Reranker | Depuración y compare | Se pierde explicación del reordenamiento. |

## 14. Configuración y ejecución

### Requisitos previos

Se requieren los índices ya construidos:

```text
data/indexes/bm25
data/indexes/chroma
```

La búsqueda vectorial requiere `OPENAI_API_KEY` porque genera el embedding de la query. Si se usa el reranker de Jina, se requieren `JINA_API_KEY`, conectividad HTTPS y cuota disponible. Puede desactivarse con `--no-rerank`.

Variables relevantes:

```bash
HYBRID_BM25_TOP_K=40
HYBRID_EMBEDDING_TOP_K=40
HYBRID_FINAL_TOP_K=10
HYBRID_RRF_K=60
RERANK_ENABLED=true
JINA_API_KEY=tu_api_key_de_jina
RERANKER_MODEL=jina-reranker-v3
RERANKER_API_URL=https://api.jina.ai/v1/rerank
RERANKER_TIMEOUT_SECONDS=60
RERANK_CANDIDATE_K=30
RERANK_TOP_K=6
```

### Búsqueda híbrida

```bash
python -m src.retrieval.hybrid.cli search --query "¿Cómo se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --bm25-top-k 40 --embedding-top-k 40 --final-top-k 10 --show-fusion-details
```

Sin reranking:

```bash
python -m src.retrieval.hybrid.cli search --query "¿Cómo se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --no-rerank --final-top-k 10
```

Con filtros:

```bash
python -m src.retrieval.hybrid.cli search --query "renovación mantenimiento" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --source-file "documento.pdf" --max-security-level 3
```

### Chat de retrieval

```bash
python -m src.retrieval.hybrid.cli chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

### Batch

```bash
python -m src.retrieval.hybrid.cli batch --questions-file preguntas.txt --output retrieval_batch.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

### Comparación de modos

```bash
python -m src.retrieval.hybrid.cli compare --query "¿Qué derechos tiene el cliente por el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --top-k 5
```

### Evaluación

```bash
python -m src.retrieval.hybrid.cli eval --dataset data/evaluation/retrieval_questions.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --rerank-candidate-k 30 --rerank-top-k 6
```

El código espera un dataset JSON con consultas y campos como `expected_chunk_ids` o `expected_source_file`. En el árbol inspeccionado no se ha encontrado `data/evaluation/retrieval_questions.json`; por tanto, el comando existe, pero el dataset de ejemplo no está confirmado localmente.

### Generación con Ollama

```bash
python -m src.retrieval.hybrid.cli answer --query "¿Cómo se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --ollama-model llama3.1:8b
```

```bash
python -m src.retrieval.hybrid.cli answer-chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

## 15. Decisiones técnicas y justificación

| Decisión implementada | Evidencia en código | Problema que resuelve | Ventajas | Limitaciones o riesgos | Impacto sobre el RAG |
| --------------------- | ------------------- | --------------------- | -------- | ---------------------- | -------------------- |
| Mantener BM25 y embeddings separados | `HybridRetriever` carga `BM25Retriever` y `EmbeddingRetriever` | Evita acoplar índices con naturalezas distintas. | Modularidad y depuración independiente. | Requiere mantener ambos artefactos sincronizados. | Permite combinación híbrida. |
| Fusión por RRF | `fuse_rankings` | Scores heterogéneos no comparables. | Usa posiciones y no puntuaciones crudas. | Depende de rankings iniciales. | Ranking combinado más trazable. |
| Deduplicar por `chunk_id` | `fused.setdefault(chunk_id, ...)` | Evita duplicados entre recuperadores. | Conserva contribuciones de ambas fuentes. | No detecta duplicados semánticos. | Reduce redundancia directa. |
| Pesos BM25/embedding configurables | `bm25_weight`, `embedding_weight` | Permite ajustar influencia relativa. | Flexibilidad. | Sin evaluación, el ajuste puede ser arbitrario. | Afecta orden RRF. |
| Prefiltros y postfiltros | `pre_filters`, `apply_post_filters` | Evita resultados fuera de restricciones. | Doble control antes y después de fusión. | Filtros incorrectos reducen cobertura. | Mejora control operativo. |
| Seguridad por nivel máximo | `add_security_pre_filter`, `apply_post_filters` | Excluir niveles superiores. | Mecanismo simple y verificable. | No es autorización por usuario. | Reduce exposición si metadatos son correctos. |
| Reranking Jina API | `JinaReranker` | Reordenar candidatos fusionados mediante un servicio especializado. | Evita cargar el modelo local y conserva la interfaz de ranking. | Dependencia de red, credencial, cuota, privacidad y proveedor. | Mejora potencial sin métrica cuantificada. |
| `allow_partial` | `_safe_search` | Manejar fallo de una fuente. | Degradación controlada si se activa. | Puede ocultar pérdida de cobertura. | Aumenta disponibilidad a costa de señales. |
| Diagnósticos | `RetrievalDiagnostics` | Registrar conteos, warnings y tiempos. | Facilita depuración. | No se persisten automáticamente. | Apoya análisis operativo. |
| Contexto con fuentes | `build_evidence_context` | Preparar evidencia para LLM. | Citas y límites de contexto. | No expande contexto padre. | Mejora trazabilidad de respuesta. |

## 16. Robustez, errores y casos límite

| Caso | Mecanismo | Comportamiento | Riesgo residual |
| ---- | --------- | -------------- | --------------- |
| Índice BM25 no existe | `_validate_config` | Lanza `FileNotFoundError`. | No hay fallback salvo configurar otro índice. |
| Chroma no existe | `_validate_config` | Lanza `FileNotFoundError`. | No hay búsqueda vectorial sin índice. |
| Query vacía | `HybridRetriever.search` | Lanza `ValueError`. | `raw_results` no aplica esta validación. |
| `final_top_k` incoherente | `_validate_config` | Lanza `ValueError`. | Requiere ajustar top-k. |
| `rrf_k <= 0` | `fuse_rankings` y `_validate_config` | Lanza `ValueError`. | Ninguno si se valida. |
| Rerank top mayor que candidatos | `_validate_config` | Lanza `ValueError`. | Requiere configuración coherente. |
| Fallo BM25 o embeddings | `_safe_search` | Propaga error o devuelve vacío si `allow_partial=True`. | Resultados parciales reducen cobertura. |
| Filtro sin coincidencias | Filtros/pre/post | Devuelve lista vacía. | Puede confundirse con ausencia real de información. |
| Seguridad sin metadato | `apply_post_filters` | Descarta si hay `max_security_level`. | Puede perder chunks con metadatos incompletos. |
| Jina devuelve error HTTP o falla la red | `JinaReranker` | Lanza `RuntimeError` con contexto no sensible. | Interrumpe la consulta si no se desactiva el reranking. |
| Jina devuelve índices o scores inválidos | `JinaReranker.rerank` | Lanza `RuntimeError`. | Evita asociar scores a chunks incorrectos. |
| Sin fuentes para generación | `OllamaRAGGenerator.answer` | Responde que no hay contexto suficiente. | No intenta nueva búsqueda. |

### Limitaciones actuales

Limitaciones observables:

| Limitación | Evidencia | Consecuencia |
| ---------- | --------- | ------------ |
| Sin análisis de intención | No hay módulo de query analysis. | No genera filtros automáticamente. |
| Sin reescritura/expansión de query | No aparece en retrieval. | Consultas pobres pueden recuperar poco. |
| Filtros limitados | `SUPPORTED_FILTERS` tiene cuatro claves. | No filtra por artículo, capítulo o idioma. |
| Sin deduplicación semántica | Solo se agrupa por `chunk_id`. | Chunks similares pueden repetirse. |
| Sin diversificación | No hay MMR ni límites por documento. | Puede concentrar resultados en una fuente. |
| Sin parent-child retrieval | No hay expansión contextual jerárquica. | El contexto puede ser parcial. |
| Dataset de evaluación no presente | No existe `data/evaluation/` inspeccionado. | No hay métricas locales reproducibles. |
| Reranker remoto | Jina API consume cuota y envía consulta y candidatos al proveedor. | Puede introducir latencia, indisponibilidad y consideraciones de privacidad. |
| Dependencia de OpenAI para embeddings de query | `EmbeddingRetriever` usa `OpenAIEmbeddingClient`. | La búsqueda híbrida depende de API key/red para la rama vectorial. |

### Aspectos pendientes de confirmar

Los siguientes puntos aparecen como ambiguos o no cerrados a partir del código inspeccionado:

| Aspecto pendiente de confirmar | Motivo |
| ------------------------------ | ------ |
| Dataset estable de evaluación | La CLI soporta `eval`, pero no se ha encontrado `data/evaluation/retrieval_questions.json` en el árbol inspeccionado. |
| Calibración óptima de `bm25_top_k`, `embedding_top_k`, `rrf_k` y `rerank_top_k` | Existen valores por defecto, pero no una evaluación local que demuestre que son óptimos. |
| Política completa de permisos por usuario | Hay filtrado por `security_level_id` y `max_security_level`, pero no autorización por identidad o rol. |
| Estrategia ante fallo del reranker | El código reintenta FP16 en FP32, pero no degrada automáticamente a RRF si el reranker falla definitivamente. |
| Expansión de contexto o parent-child retrieval | No se observa implementado; si se desea, debe diseñarse explícitamente. |

## 17. Relación con generación y calidad final de respuesta

Los comandos `answer` y `answer-chat` conectan retrieval híbrido con generación Ollama. El generador no consulta índices; recibe los chunks ya recuperados. `build_evidence_context` transforma resultados en bloques:

```text
[S1] chunk_id=... | documento=... | paginas=... | seccion=...
contenido del chunk
```

El prompt del generador instruye a usar exclusivamente el contexto y citar fuentes `[S1]`, `[S2]`, etc. Esto puede reducir el riesgo de respuestas sin soporte documental si el contexto recuperado es relevante y suficiente, pero no elimina alucinaciones por garantía formal. Si el retrieval devuelve ruido o evidencia incompleta, el LLM puede responder de forma incompleta o indicar que no hay suficiente información.

Factores del retrieval que afectan a generación:

| Factor | Impacto |
| ------ | ------- |
| Relevancia de chunks | Determina qué evidencia está disponible. |
| Orden final | Define prioridad dentro del contexto. |
| Presupuesto `RAG_MAX_CONTEXT_CHARS` | Limita cuántos resultados llegan al LLM. |
| Metadatos de fuente | Permiten citas y auditoría. |
| Filtros de seguridad | Pueden excluir contexto no permitido o, si fallan, dejar pasar contenido indebido. |
| Reranking | Modifica qué chunks quedan en el top final. |

La calidad final depende de la cadena completa: limpieza, chunking, indexación, recuperación, fusión, reranking y construcción de contexto.

## 18. Recomendaciones de evolución futura

| Recomendación | Problema que aborda | Módulo afectado | Beneficio esperado | Riesgo o coste | Prioridad | Criterio de validación |
| ------------- | ------------------- | --------------- | ------------------ | -------------- | --------- | ---------------------- |
| Crear dataset real de evaluación | No hay dataset local confirmado. | `data/evaluation/`, `diagnostics.py` | Medir hit@k y MRR de forma reproducible. | Requiere etiquetado. | Alta | Dataset versionado con `expected_chunk_ids`. |
| Evaluar top-k y RRF sistemáticamente | Parámetros actuales no calibrados por evidencia local. | `config.py`, `diagnostics.py` | Ajuste basado en métricas. | Coste experimental. | Alta | Comparativa por configuración. |
| Query rewriting opcional | Consultas vagas o mal formuladas. | Nuevo módulo de query analysis | Mayor cobertura potencial. | Riesgo de alterar intención. | Media | Tests con queries originales y reescritas. |
| Detección explícita de filtros | El usuario puede mencionar documentos sin pasar flags. | CLI/retrieval | Mejor precisión en consultas documentales. | Resolución incorrecta puede eliminar resultados. | Media | Evaluación con consultas que mencionen fuentes. |
| Deduplicación semántica | Chunks distintos pueden contener contenido similar. | RRF/postproceso | Más diversidad de contexto. | Puede eliminar evidencia repetida útil. | Media | Métrica de diversidad y revisión manual. |
| MMR o diversificación por documento | Riesgo de concentración en una fuente. | Post-RRF | Cobertura documental más amplia. | Puede bajar precisión top-1. | Baja | Comparación precisión/diversidad. |
| Parent-child retrieval | Chunks finales pueden carecer de contexto ampliado. | Chunking/retrieval/generation | Contexto más completo para LLM. | Mayor coste de contexto. | Media | Pruebas con preguntas que requieren contexto de sección. |
| Telemetría persistente de latencia | Diagnósticos no se guardan automáticamente. | `retriever.py`, CLI | Seguimiento operativo. | Añade artefactos/logs. | Baja | Reportes con tiempos por etapa. |
| Control de acceso por usuario | `max_security_level` no es autorización completa. | Filtros/seguridad | Seguridad más realista. | Requiere modelo de identidad/permisos. | Alta | Tests por usuario/rol y documentos restringidos. |
| Manejo explícito de fallback de reranker | Fallos del reranker pueden interrumpir. | `retriever.py` | Degradar a RRF si se decide. | Puede ocultar errores de modelo. | Media | Test de fallo reranker con salida RRF documentada. |

## 19. Conclusión

El retrieval híbrido es el punto de integración entre índices y generación. En este proyecto ejecuta BM25 y búsqueda vectorial, aplica filtros por metadatos, fusiona rankings mediante RRF, deduplica por `chunk_id`, puede rerankear mediante Jina API y devuelve resultados trazables para consulta, comparación, evaluación o generación con Ollama.

Las decisiones principales son mantener índices separados, fusionar por posiciones en lugar de sumar scores, conservar metadatos de origen, aplicar seguridad por nivel máximo cuando se solicita y usar reranking sobre un conjunto limitado de candidatos. Estas decisiones responden a la necesidad de combinar coincidencia exacta y similitud semántica sin perder auditoría documental.

Sus limitaciones actuales son igualmente relevantes: no hay análisis automático de intención, no hay expansión de query, los filtros son limitados, no existe diversificación avanzada ni parent-child retrieval, y el dataset de evaluación citado en ejemplos no está presente en el árbol inspeccionado. La calidad del contexto final depende de que `chunks.json`, BM25, Chroma, metadatos y parámetros de retrieval permanezcan sincronizados.

Mantener la compatibilidad exige preservar `chunk_id`, `content`, metadatos de fuente y seguridad, formatos de resultado, configuración de índices y contratos consumidos por generación. Cualquier cambio en estas piezas debe revisarse junto con BM25, embeddings, retrieval híbrido, reranking y contexto Ollama.
