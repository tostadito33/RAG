# Mapa y trazabilidad del proyecto

## 1. Alcance de esta auditoría

Este documento resume el funcionamiento real observado en el repositorio `RAG_Ngrok_Final`. La prioridad de análisis ha sido el código ejecutable, los tests y los artefactos ya generados. La documentación existente se ha usado como apoyo, pero no como prueba suficiente de implementación.

No se han ejecutado comandos que llamen a OpenAI, descarguen modelos, arranquen Ollama, inicien ngrok, reindexen datos o regeneren outputs.

## 2. Visión general del sistema

El proyecto implementa un pipeline RAG documental centrado en PDFs corporativos. El flujo real transforma documentos PDF en Markdown limpio, genera chunks trazables, construye índices BM25 y vectoriales, recupera evidencias mediante una estrategia híbrida, reordena candidatos con un reranker local y genera respuestas con Ollama.

Flujo offline de preparación:

```text
PDFs/*.pdf
-> src.cli / DocumentProcessor
-> extracción por página con OpenAI
-> outputs/<documento>/document_raw.md
-> limpieza/canonicalización con OpenAI
-> outputs/<documento>/document_limpio.md
-> outputs/<documento>/document_metadata.json
-> chunking semántico jerárquico
-> outputs/<documento>/chunks.json
-> índice BM25 local
-> índice vectorial OpenAI embeddings + Chroma
```

Flujo online de consulta:

```text
pregunta del usuario
-> BM25Retriever.search
-> EmbeddingRetriever.search
-> Reciprocal Rank Fusion
-> filtros técnicos y de nivel máximo de seguridad
-> reranking mediante Jina API, si está habilitado
-> contexto numerado [S1], [S2]
-> Ollama /api/chat
-> respuesta con fuentes
```

## 3. Árbol resumido de carpetas relevantes

```text
.
├── AGENTS.md
├── README.md
├── PROJECT_HANDOFF.md
├── preguntas.txt
├── .env.example
├── requirements.txt
├── PDFs/
├── prompts/
│   ├── page_extraction_prompt.txt
│   └── document_structure_prompt.txt
├── src/
│   ├── cli.py
│   ├── config.py
│   ├── extraccion_limpieza/
│   ├── chunking/
│   ├── indexing/
│   │   ├── bm25/
│   │   └── embeddings/
│   ├── retrieval/hybrid/
│   └── generation/ollama/
├── tests/
├── outputs/
├── data/indexes/bm25/
├── data/indexes/chroma/
└── docs/
    ├── 01_extraccion_y_limpieza.md
    ├── ...
    ├── 09_interfaz_web_y_exposicion_remota.md
    └── tfg/
```

No se ha localizado un módulo funcional `src/agents/`.

## 4. Mapa de módulos y responsabilidades

| Módulo | Responsabilidad real | Evidencia principal |
|---|---|---|
| `src/cli.py` | CLI principal para procesado, chunking y pipeline. Puede construir BM25 por defecto en `pipeline`; embeddings solo con `--build-embeddings`. | `main()`, subcomandos `process-file`, `process-all`, `chunk-file`, `chunk-all`, `pipeline`. |
| `src/config.py` | Carga configuración de extracción desde `.env`; valida modo de extracción y seguridad. | `load_settings()`. |
| `src/extraccion_limpieza/processor.py` | Orquesta PDF -> raw -> limpio -> metadata; calcula hash; usa registro; elimina artefactos intermedios. | `DocumentProcessor.process_file()`. |
| `src/extraccion_limpieza/openai_client.py` | Cliente OpenAI Responses para extracción JSON por página y limpieza textual. | `extract_page_from_image()`, `extract_page_from_pdf()`, `canonicalize_document()`. |
| `src/extraccion_limpieza/metadata.py` | Modelo de `document_metadata.json`. | `DocumentMetadata`, `write_document_metadata()`. |
| `src/extraccion_limpieza/security.py` | Niveles A-D con `level_id` 0-3. | `SecurityMetadata`, `security_from_level()`. |
| `src/chunking/chunker.py` | Lee `document_limpio.md` y `document_metadata.json`; genera `chunks.json`; actualiza metadata con sección `chunking`. | `chunk_document_folder()`, `Chunk.to_dict()`. |
| `src/indexing/bm25/` | Construcción, persistencia y consulta BM25 local. | `BM25Indexer`, `BM25Retriever`, `SpanishBM25Tokenizer`. |
| `src/indexing/embeddings/` | Carga chunks, genera embeddings OpenAI, persiste en Chroma y consulta vectorial. | `EmbeddingIndexer`, `EmbeddingRetriever`. |
| `src/retrieval/hybrid/` | Recuperación híbrida, RRF, filtros, reranking, diagnósticos, CLI y UI. | `HybridRetriever`, `fuse_rankings()`, `JinaReranker`, `cli.py`, `chat_ui.py`. |
| `src/generation/ollama/` | Construcción de contexto, cliente Ollama, generación y formateo. | `build_evidence_context()`, `OllamaRAGGenerator`, `OllamaClient`. |
| `tests/` | Tests unitarios con dobles/fakes para evitar APIs externas. | `test_processor.py`, `test_chunking.py`, `test_hybrid_retrieval.py`, etc. |

## 5. Entradas, salidas y formatos por fase

| Fase | Entrada real | Salida real | Contrato relevante |
|---|---|---|---|
| Ingesta | PDFs en `PDFs/` o ruta PDF explícita. | Carpeta `outputs/<slug>/`. | Solo PDF está implementado como entrada funcional. |
| Extracción | PDF, prompt `page_extraction_prompt.txt`, OpenAI. | `document_raw.md`. | Marcadores de metadatos y páginas en comentarios Markdown. |
| Limpieza | `document_raw.md`, prompt `document_structure_prompt.txt`, OpenAI. | `document_limpio.md`. | Markdown canónico sin depender de frontmatter. |
| Metadata | PDF, hash, settings, seguridad. | `document_metadata.json`, `outputs/document_registry.json`. | `document_id`, hash, páginas, seguridad, extracción, limpieza, calidad. |
| Chunking | `document_limpio.md` + `document_metadata.json`. | `chunks.json`; actualización de `document_metadata.json`. | Lista `chunks` con campos trazables. |
| BM25 | `chunks.json`, campo `content_for_bm25`. | `data/indexes/bm25/`. | `bm25_index.pkl`, `bm25_chunks.json`, `bm25_config.json`, `bm25_stats.json`. |
| Embeddings | `chunks.json`, campo `content_for_embedding`. | `data/indexes/chroma/`. | Chroma persistente, `embedding_index_config.json`, `embedding_index_stats.json`. |
| Retrieval híbrido | Índice BM25, Chroma, query. | Lista de resultados comunes. | `chunk_id`, `score`, `rank`, `retriever`, `metadata`, `fusion`, `rerank`. |
| Generación | Resultados híbridos. | `RAGAnswer` y Markdown/JSON. | Fuentes `S1`, `S2`, chunks omitidos, modelo. |
| UI web | `HybridRetriever` + `OllamaRAGGenerator`. | HTTP local y JSON de `/api/answer`. | Sin autenticación propia. |

## 6. Estructura real de cada chunk

`src/chunking/chunker.py` genera chunks con los campos siguientes:

```text
chunk_id
document_id
source_file
file_hash_sha256
pages
section_path
content
content_for_embedding
content_for_bm25
security_level
security_level_id
token_count
char_count
should_index
```

La muestra `outputs/AHORA_CRM/chunks.json` confirma esta estructura. En esa misma muestra se observa que algunos chunks tienen `pages: []`, por lo que la trazabilidad por página existe como campo, pero no siempre queda poblada tras limpieza/chunking.

## 7. Tecnologías, librerías, modelos y servicios verificados

| Elemento | Uso real | Evidencia |
|---|---|---|
| OpenAI Responses API | Extracción por imagen/PDF de página y canonicalización del documento. | `OpenAIExtractionClient`. |
| OpenAI embeddings | Embeddings de chunks y query. | `OpenAIEmbeddingClient`, modelo por defecto `text-embedding-3-large`. |
| PyMuPDF | Conteo de páginas, renderizado y extracción de páginas. | `pdf_utils.py`, dependencia `pymupdf`. |
| Pydantic | Schemas de extracción, metadata y validación. | `schemas.py`, `metadata.py`. |
| rank-bm25 | Implementación BM25 si está disponible. | `BM25Indexer`; fallback `LocalBM25Okapi`. |
| ChromaDB | Persistencia vectorial local. | `get_collection()` y artefactos `chroma.sqlite3`. |
| Jina API | Reranking remoto de candidatos. | `JinaReranker`, modelo por defecto `jina-reranker-v3`. |
| torch / transformers | Dependencias del reranker local. | `requirements.txt`, `reranker.py`. |
| Ollama | Generación local mediante `/api/chat`. | `OllamaClient`. |
| ngrok | Túnel temporal para `chat-ui`. | `ngrok.py`, `chat_ui_ngrok.py`. |
| unittest | Tests automatizados. | Carpeta `tests/`. |

## 8. Comandos principales identificados

```bash
python -m src.cli process-file "PDFs/documento.pdf"
python -m src.cli process-all
python -m src.cli chunk-file "outputs/NombreDocumento"
python -m src.cli chunk-all
python -m src.cli pipeline
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai
python -m src.retrieval.hybrid.cli search --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli answer --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli chat-ui --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli chat-ui --ngrok --host 127.0.0.1 --port 7860 --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

La CLI de retrieval también incluye `chat`, `answer-chat`, `batch`, `compare` y `eval`.

## 9. Artefactos generados observados

| Ruta | Estado observado |
|---|---|
| `PDFs/` | 109 PDFs. |
| `outputs/` | 109 carpetas de documento con `chunks.json`. |
| `outputs/document_registry.json` | Registro por hash y estado. |
| `data/indexes/bm25/bm25_stats.json` | 2913 chunks totales, 2913 indexados, 0 omitidos. |
| `data/indexes/chroma/embedding_index_stats.json` | 109 ficheros, 2913 chunks indexados, modelo `text-embedding-3-large`, 3072 dimensiones. |
| `data/indexes/chroma/chroma.sqlite3` y carpeta HNSW | Persistencia Chroma local. |
| `preguntas.txt` | Archivo vacío en el estado inspeccionado. |

Estos números describen el estado local inspeccionado; no son un contrato permanente del código.

## 10. Tabla de trazabilidad entre documentación y código

| Documento | Estado frente al código | Observaciones |
|---|---|---|
| `README.md` | Mayoritariamente alineado. | Describe el flujo real, comandos y limitaciones. Debe mantener matices sobre dataset de evaluación y seguridad. |
| `PROJECT_HANDOFF.md` | Alineado con la implementación observada. | Identifica correctamente ausencia de dataset confirmado, mojibake y límites de seguridad. |
| `docs/01_extraccion_y_limpieza.md` | Alineado en la arquitectura general. | Debe mantener claro que la limpieza principal actual es canonicalización OpenAI directa desde `processor.py`; no todos los auxiliares de `cleaner.py` son el camino principal. |
| `docs/02_chunking.md` | Alineado. | El contrato de chunks coincide con `chunker.py`. |
| `docs/03_indexacion_bm25.md` | Alineado. | Matiza correctamente que BM25 no implementa permisos autónomos. |
| `docs/04_embeddings_y_base_vectorial.md` | Alineado. | Debe conservar que Chroma es local y no servidor externo. |
| `docs/05_retrieval_hibrido.md` | Alineado. | RRF y reranking están implementados. |
| `docs/06_generacion_y_respuesta.md` | Alineado. | La generación consume chunks recuperados, no PDFs. |
| `docs/07_validacion_y_evaluacion.md` | Parcial. | Hay métricas hit@k y MRR, pero no dataset estable observado en `data/evaluation/`. |
| `docs/08_decisiones_tecnicas_y_limitaciones.md` | Alineado. | Recoge limitaciones importantes. |
| `docs/09_interfaz_web_y_exposicion_remota.md` | Alineado. | Debe seguir diferenciando ngrok de despliegue productivo. |
| `docs/tfg/Memoria_TFG.md` | Borrador parcialmente alineado. | Contiene afirmaciones que deben matizarse sobre formatos múltiples, permisos de usuario, tickets, base de datos e integración empresarial. |

## 11. Clasificación de funcionalidades

| Funcionalidad | Clasificación | Evidencia |
|---|---|---|
| Ingesta PDF | Implementado y verificable | `pdf_utils.py`, `DocumentProcessor`, 109 PDFs procesados. |
| Ingesta Word/HTML/otros | No localizado o sin evidencia suficiente | No hay flujo funcional no PDF. |
| Extracción por página con OpenAI | Implementado y verificable | `extract_page_from_image()`, `extract_page_from_pdf()`. |
| Limpieza/canonicalización OpenAI | Implementado y verificable | `canonicalize_document()`, `document_limpio.md`. |
| Registro por hash SHA-256 | Implementado y verificable | `hashing.py`, `registry.py`, `outputs/document_registry.json`. |
| Seguridad A-D como metadato | Implementado y verificable | `security.py`, chunks e índices. |
| Control de permisos por usuario/sesión | Documentado o diseñado, pero no implementado | No hay autenticación, sesiones, roles ni usuarios. |
| Chunking semántico jerárquico | Implementado y verificable | `chunker.py`, `chunks.json`. |
| BM25 local | Implementado y verificable | `BM25Indexer`, `BM25Retriever`, índice persistido. |
| Embeddings OpenAI + Chroma | Implementado y verificable | `EmbeddingIndexer`, Chroma persistido. |
| Recuperación léxica | Implementado y verificable | `BM25Retriever.search()`. |
| Recuperación semántica | Implementado y verificable | `EmbeddingRetriever.search()`. |
| Fusión RRF | Implementado y verificable | `fuse_rankings()`, tests. |
| Reranking mediante Jina API | Implementado y verificable con transporte simulado | `JinaReranker`, tests con fake de la API. |
| Reranker determinista | Implementado parcialmente | Existe para tests/diagnóstico, no es el reranker operativo por defecto. |
| Filtros por metadata | Implementado y verificable | `filters.py`, BM25 y embeddings. |
| Generación con Ollama | Implementado y verificable | `OllamaRAGGenerator`, `OllamaClient`, tests con cliente falso. |
| UI web local | Implementado y verificable | `chat_ui.py`, assets, tests. |
| Exposición ngrok | Implementado parcialmente | Código y tests existen; requiere instalación/configuración externa. |
| Evaluación hit@k/MRR | Implementado parcialmente | `diagnostics.py`; falta dataset estable observado. |
| nDCG u otras métricas avanzadas | Trabajo futuro | No localizado en código. |
| Agentes de tickets | Integración conceptual externa al alcance principal | Mencionado en memoria, sin código funcional. |
| Agente de base de datos/SQL | Integración conceptual externa al alcance principal | Mencionado en memoria, sin código funcional. |
| Despliegue productivo | Trabajo futuro | Solo UI local y ngrok temporal. |

## 12. Limitaciones técnicas verificadas

- La ingesta funcional está centrada en PDFs.
- OpenAI es requisito para extracción, limpieza y embeddings.
- Ollama local es requisito para generación final.
- El reranker BGE puede requerir recursos de CPU/GPU y dependencias pesadas.
- Los filtros de seguridad son técnicos y basados en metadata; no equivalen a autenticación ni autorización corporativa por usuario.
- `preguntas.txt` está vacío y no se observó `data/evaluation/retrieval_questions.json`; la evaluación automática existe como herramienta, pero falta dataset estable.
- Hay mojibake visible en documentación, metadatos y outputs generados, por ejemplo caracteres como `Ã³` o `Â°`.
- `document_limpio.md` no debe depender de frontmatter; el metadata real vive en `document_metadata.json`.
- El pipeline principal construye BM25 salvo `--skip-bm25`, pero no construye embeddings salvo `--build-embeddings`.
- No hay historial Git disponible en la carpeta inspeccionada.

## 13. Dependencias críticas entre fases

| Cambio | Impacto esperado |
|---|---|
| Cambiar `document_limpio.md` | Requiere regenerar `chunks.json`; probablemente BM25 y Chroma. |
| Cambiar estructura de `chunks.json` | Requiere actualizar BM25, embeddings, retrieval, tests y documentación. |
| Cambiar `content_for_bm25` | Requiere reconstruir BM25. |
| Cambiar `content_for_embedding`, modelo o dimensiones | Requiere reconstruir Chroma. |
| Cambiar semántica de `security_level_id` | Requiere revisar filtros, índices existentes, tests y UI. |
| Cambiar prompts de extracción/limpieza | Requiere reprocesar documentos afectados y revisar calidad manualmente. |
