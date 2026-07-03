# PROJECT_HANDOFF.md

Documento tecnico de traspaso del proyecto RAG. Fuente de verdad utilizada: codigo actual del repositorio, prompts, tests, `.env.example` y artefactos observados en `outputs/` y `data/indexes/`.

## Estado actual

El proyecto implementa un pipeline RAG documental sobre PDFs corporativos. El alcance funcional actual incluye:

- Extraccion fiel de PDFs con OpenAI, pagina a pagina.
- Limpieza/canonicalizacion documental con OpenAI.
- Generacion de contratos estables: `document_raw.md`, `document_limpio.md`, `document_metadata.json`, `chunks.json`.
- Chunking semantico jerarquico.
- Indexacion BM25 local.
- Indexacion vectorial con OpenAI embeddings y ChromaDB.
- Recuperacion hibrida BM25 + embeddings mediante RRF.
- Reranking remoto con Jina API y modelo configurable, por defecto `jina-reranker-v3`.
- Generacion final con Ollama a partir de chunks recuperados.
- Tests unitarios con `unittest`.

## Objetivo funcional

Construir un RAG empresarial trazable y de alta calidad sobre documentos internos. El sistema debe responder preguntas usando evidencia recuperada desde chunks documentales, conservando documento origen, seccion, paginas cuando existan, seguridad y puntuaciones de retrieval.

El proyecto prioriza calidad de retrieval, modularidad y trazabilidad sobre velocidad de demo.

## Arquitectura tecnica

```text
src/cli.py
  Orquesta procesado, chunking, pipeline, BM25 y embeddings opcionales.

src/config.py
  Carga Settings desde .env.

src/extraccion_limpieza/
  processor.py       Orquestador de PDF -> raw -> limpio -> metadata.
  openai_client.py   Cliente OpenAI Responses API para JSON estructurado y texto.
  schemas.py         Modelos Pydantic de extraccion por pagina.
  metadata.py        Modelos de document_metadata.json.
  registry.py        Registro de documentos por hash.
  security.py        Niveles A-D.
  validation.py      Validaciones de extraccion.
  pdf_utils.py       PyMuPDF, render y utilidades PDF.
  prompts.py         Renderizado con string.Template.

src/chunking/
  chunker.py         Parser Markdown, splitting y escritura de chunks.json.

src/indexing/bm25/
  builder.py         Carga chunks, tokeniza, construye BM25 y estadisticas.
  retriever.py       Busqueda BM25 con formato comun.
  tokenizer.py       Tokenizador espanol determinista.
  storage.py         Persistencia pickle/JSON.
  cli.py             CLI BM25.

src/indexing/embeddings/
  builder.py         OpenAI embeddings + Chroma upsert.
  chunk_loader.py    Preparacion de chunks y metadatos Chroma.
  retriever.py       Busqueda vectorial y formato comun.
  storage.py         Coleccion Chroma y ficheros de stats/config.
  openai_client.py   Cliente embeddings OpenAI con batching/reintentos.
  cli.py             CLI embeddings.

src/retrieval/hybrid/
  retriever.py       BM25 + embeddings + RRF + reranker.
  rrf.py             Reciprocal Rank Fusion.
  reranker.py        BGE reranker y reranker determinista de tests.
  filters.py         Filtros y seguridad.
  diagnostics.py     Evaluacion hit@k/MRR.
  formatter.py       Salidas json/pretty/chunks/compare.
  cli.py             CLI de retrieval, batch, eval, answer y answer-chat.

src/generation/ollama/
  config.py          Configuracion Ollama/RAG.
  client.py          HTTP client para /api/chat.
  context.py         Contexto numerado [S1], [S2].
  generator.py       Prompt RAG y RAGAnswer.
  formatter.py       Markdown/JSON.
```

## Flujo de datos completo

```text
PDFs/*.pdf
  -> DocumentProcessor.process_file/process_all
  -> SHA-256 + document_registry.json
  -> extraccion pagina a pagina con OpenAI
  -> outputs/<slug>/document_raw.md
  -> limpieza IA con document_structure_prompt.txt
  -> outputs/<slug>/document_limpio.md
  -> outputs/<slug>/document_metadata.json
  -> chunk_document_folder/chunk_all_documents
  -> outputs/<slug>/chunks.json
  -> BM25Indexer -> data/indexes/bm25/
  -> EmbeddingIndexer -> data/indexes/chroma/
  -> HybridRetriever.search
  -> BM25Retriever.search + EmbeddingRetriever.search
  -> RRF
  -> JinaReranker si esta activo
  -> OllamaRAGGenerator.answer
  -> respuesta Markdown o JSON con fuentes
```

## Puntos de entrada

CLI principal:

```bash
python -m src.cli process-file "PDFs/documento.pdf"
python -m src.cli process-all
python -m src.cli chunk-file "outputs/NombreDocumento"
python -m src.cli chunk-all
python -m src.cli pipeline
```

CLI BM25:

```bash
python -m src.indexing.bm25.cli index-file --input "outputs/NombreDocumento/chunks.json" --output data/indexes/bm25
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
python -m src.indexing.bm25.cli search --index data/indexes/bm25 --query "que incluye el mantenimiento" --top-k 10
```

CLI embeddings:

```bash
python -m src.indexing.embeddings.cli index-file --input "outputs/NombreDocumento/chunks.json" --persist-dir data/indexes/chroma --collection rag_chunks_openai
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai
python -m src.indexing.embeddings.cli search --persist-dir data/indexes/chroma --collection rag_chunks_openai --query "consulta" --top-k 10
python -m src.indexing.embeddings.cli stats --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

CLI retrieval/generacion:

```bash
python -m src.retrieval.hybrid.cli search --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli batch --questions-file preguntas.txt --output retrieval_batch.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli compare --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --top-k 5
python -m src.retrieval.hybrid.cli eval --dataset data/evaluation/retrieval_questions.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli answer --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli answer-chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli chat-ui --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli chat-ui --ngrok --host 127.0.0.1 --port 7860 --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

## Dependencias entre fases

- Extraccion necesita PDFs y `OPENAI_API_KEY`.
- Limpieza depende de `document_raw.md` y OpenAI.
- Chunking depende de `document_limpio.md` y `document_metadata.json`.
- BM25 depende de `chunks.json`.
- Embeddings dependen de `chunks.json`, `OPENAI_API_KEY` y Chroma.
- Retrieval hibrido depende de indice BM25 y persistencia Chroma.
- Reranking depende de `JINA_API_KEY`, conectividad y cuota disponible en Jina API.
- Generacion depende de retrieval hibrido y Ollama local.

No acoplar BM25 con embeddings: ambos consumen `chunks.json` y producen resultados en formato comun.

## Formatos de datos

### `document_raw.md`

Salida de extraccion fiel. Incluye comentarios iniciales:

```text
<!-- document_id: ... -->
<!-- source_file: ... -->
<!-- file_hash_sha256: ... -->
<!-- security_level: ... -->
<!-- extraction_model: ... -->
```

Despues contiene titulo, separadores `---`, marcadores `<!-- page: X -->`, `<!-- page_type: ... -->` y Markdown extraido.

### `document_limpio.md`

Markdown canonico para RAG generado por OpenAI. El prompt pide eliminar metadatos internos, page markers, headers, footers, indices redundantes y ruido visual sin valor. El codigo actual no aplica una validacion bloqueante de tokens criticos entre raw y limpio.

### `document_metadata.json`

Campos principales:

- `document_id`
- `source_file`
- `normalized_name`
- `original_path`
- `output_dir`
- `file_hash_sha256`
- `file_size_bytes`
- `page_count`
- `security`: `level`, `level_id`, `label`, `classification_source`, `classification_confidence`
- `extraction`: modelo, estado, fecha, paginas correctas/fallidas, `prompt_version`
- `cleaning`: estado, fecha, version
- `quality`: warnings, tokens criticos, tablas, ajustes y ruido visual
- `chunking`: se anade tras chunking

### `chunks.json`

Raiz:

```json
{
  "document_id": "...",
  "source_file": "...",
  "file_hash_sha256": "...",
  "security_level": "D",
  "chunking_version": "1.0",
  "chunking_strategy": "semantic_hierarchical_hybrid",
  "chunks": []
}
```

Chunk:

```json
{
  "chunk_id": "...",
  "document_id": "...",
  "source_file": "...",
  "file_hash_sha256": "...",
  "pages": [],
  "section_path": [],
  "content": "...",
  "content_for_embedding": "...",
  "content_for_bm25": "...",
  "security_level": "D",
  "security_level_id": 3,
  "token_count": 0,
  "char_count": 0,
  "should_index": true
}
```

### Resultado comun de retrieval

```json
{
  "chunk_id": "...",
  "document_id": "...",
  "source_file": "...",
  "content": "...",
  "score": 0.0,
  "rank": 1,
  "retriever": "bm25 | embedding | hybrid_rrf | hybrid_rrf_reranked",
  "metadata": {
    "pages": [],
    "section_path": [],
    "security_level": "D",
    "security_level_id": 3,
    "chunking_version": "1.0",
    "quality_flags": []
  }
}
```

RRF anade `fusion`; reranking anade `rerank`, `reranker_score`, `rrf_score`, `bm25_rank` y `embedding_rank`.

### Respuesta Ollama

`RAGAnswer` contiene:

- `question`
- `answer`
- `sources`: lista de fuentes `S1`, `S2`, etc.
- `model`
- `omitted_chunks`

El formateador Markdown incluye bloque `Fuentes:`.
En CLI, la salida Markdown de `answer` y `answer-chat` se imprime en streaming; la salida JSON se emite al completar la respuesta para conservar un JSON valido. `chat-ui` levanta una interfaz web local que usa el mismo flujo de retrieval hibrido y generacion con Ollama, devolviendo respuesta, fuentes y chunks recuperados en una vista visual. Con `--ngrok`, arranca `ngrok http`, muestra una URL publica HTTPS y cierra el tunel al terminar el servidor.

## Configuracion

Variables principales en `.env.example`:

- OpenAI/extraccion: `OPENAI_API_KEY`, `OPENAI_EXTRACTION_MODEL`, `PAGE_RENDER_DPI`, `EXTRACTION_MODE`, `MAX_RETRIES`, `REQUEST_TIMEOUT`, `MAX_FAILED_PAGE_RATIO`
- Rutas: `PDF_INPUT_DIR`, `OUTPUT_DIR`, `DOCUMENT_REGISTRY_PATH`
- Seguridad/duplicados: `DEFAULT_SECURITY_LEVEL`, `SKIP_DUPLICATES`
- Limpieza: `CLEANING_SINGLE_PASS_MAX_CHARS`, `CLEANING_BATCH_MAX_CHARS`
- Embeddings/Chroma: `OPENAI_EMBEDDING_MODEL`, `OPENAI_EMBEDDING_DIMENSIONS`, `CHROMA_PERSIST_DIR`, `CHROMA_COLLECTION_NAME`, `EMBEDDING_BATCH_SIZE`
- Retrieval/reranking: `HYBRID_BM25_TOP_K`, `HYBRID_EMBEDDING_TOP_K`, `HYBRID_FINAL_TOP_K`, `HYBRID_RRF_K`, `RERANK_ENABLED`, `JINA_API_KEY`, `RERANKER_MODEL`, `RERANKER_API_URL`, `RERANKER_TIMEOUT_SECONDS`, `RERANK_CANDIDATE_K`, `RERANK_TOP_K`
- Generacion: `OLLAMA_MODEL`, `OLLAMA_BASE_URL`, `OLLAMA_TEMPERATURE`, `OLLAMA_NUM_CTX`, `OLLAMA_NUM_PREDICT`, `OLLAMA_TIMEOUT_SECONDS`, `RAG_MAX_CONTEXT_CHARS`, `RAG_MAX_CHUNK_CHARS`

No incluir `.env` real en documentacion ni commits.

## Regeneracion segura de artefactos

Procesar o reprocesar documentos:

```bash
python -m src.cli process-all
python -m src.cli process-all --force
```

Regenerar chunks:

```bash
python -m src.cli chunk-all --force
```

Regenerar BM25:

```bash
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
```

Regenerar Chroma sustituyendo coleccion:

```bash
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai --replace
```

Generar resultados de retrieval:

```bash
python -m src.retrieval.hybrid.cli batch --questions-file preguntas.txt --output retrieval_batch.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Precaucion: reindexar no reextrae PDFs, pero `process-all --force` si puede sobrescribir `document_raw.md`, `document_limpio.md` y `document_metadata.json` de cada documento.

## Estado observado de artefactos

En el workspace inspeccionado:

- `outputs/` contiene multiples carpetas de documentos procesados.
- `data/indexes/bm25/` contiene `bm25_index.pkl`, `bm25_chunks.json`, `bm25_config.json`, `bm25_stats.json`.
- `data/indexes/chroma/` contiene `chroma.sqlite3`, ficheros binarios HNSW y `embedding_index_config.json`/`embedding_index_stats.json`.
- Las estadisticas observadas indican 109 ficheros y 2913 chunks indexados, pero estos numeros son artefactos del estado local, no contrato del codigo.

## Pruebas y validaciones

```bash
python -m unittest discover -s tests
python -m compileall src tests
```

Cobertura funcional de tests:

- Procesador documental y duplicados.
- Registro/metadatos.
- Limpieza y validaciones.
- Chunking y actualizacion de metadata.
- BM25, tokenizador, persistencia y busqueda.
- Embeddings, carga de chunks, metadatos Chroma y formato de resultados.
- RRF, filtros, seguridad, reranking Jina/determinista y evaluacion.
- Generacion Ollama con cliente falso.

## Riesgos y limitaciones

- El flujo real de ingesta esta centrado en PDFs.
- OpenAI es requisito para extraccion, limpieza y embeddings.
- Ollama debe estar arrancado para generacion final.
- El dataset `data/evaluation/retrieval_questions.json` se usa en ejemplos, pero no existe confirmado en el arbol actual.
- El reranker de Jina introduce dependencia de red, credencial, cuota y disponibilidad del proveedor; puede desactivarse con `--no-rerank`.
- Algunos outputs reales muestran mojibake en texto extraido/limpio; no hay fase general de reparacion de encoding para todos los artefactos.
- `cleaner.py` contiene utilidades de limpieza determinista y validacion critica, pero el flujo principal actual usa canonicalizacion directa con OpenAI desde `processor.py`.
- La clase `OllamaGenerationConfig` declara un default de modelo, pero el loader efectivo usa `.env` o `qwen2.5:1.5b`; `.env.example` propone `llama3.1:8b`.
- La evaluacion implementa hit@k y MRR; no hay nDCG.
- No borrar ni sobrescribir indices o outputs sin confirmar impacto.

## Recomendaciones de continuidad

1. Mantener nombres y contratos de `document_raw.md`, `document_limpio.md`, `document_metadata.json` y `chunks.json`.
2. Si cambia `chunks.json`, actualizar BM25, embeddings, retrieval, tests y documentacion.
3. Si cambia el prompt de limpieza, revisar manualmente documentos limpios representativos antes de reindexar todo.
4. Si se modifica seguridad, comprobar pre-filtros, post-filtros, BM25, Chroma y tests.
5. Mantener BM25 y embeddings independientes.
6. Preferir warnings configurables antes que validaciones bloqueantes nuevas sobre limpieza IA.
7. Crear un dataset real de evaluacion antes de ajustar pesos, top-k o reranking.
8. Versionar cambios de formato si se rompen artefactos ya generados.

## Preguntas abiertas

- Que modelo Ollama debe ser el estandar operativo: el de `.env.example` (`llama3.1:8b`) o el fallback del loader (`qwen2.5:1.5b`).
- Si conviene reactivar validaciones no bloqueantes de tokens criticos para URLs, credenciales, rutas y codigos.
- Si se va a soportar entrada no PDF.
- Si se debe crear un dataset de evaluacion estable en `data/evaluation/`.
- Si el mojibake observado en algunos artefactos debe tratarse en una fase especifica.
