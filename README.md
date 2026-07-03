# Pipeline documental RAG empresarial

Este repositorio implementa un pipeline RAG para documentos corporativos en PDF. El objetivo es transformar documentos internos heterogeneos en chunks trazables, indexarlos con busqueda lexica y vectorial, recuperar evidencia relevante con fusion hibrida y generar respuestas argumentadas con un LLM local de Ollama.

El proyecto esta orientado a calidad de retrieval, trazabilidad y evolucion modular, no a una demo rapida.

## Objetivo

El sistema permite consultar documentos empresariales como contratos, manuales, formaciones, convenios, procedimientos, folletos y documentacion tecnica. Para responder con precision, el pipeline conserva metadatos, secciones, paginas cuando existen, niveles de seguridad y campos de texto especificos para BM25 y embeddings.

## Arquitectura general

Flujo real implementado:

```text
PDFs originales
-> extraccion fiel con OpenAI por pagina
-> document_raw.md
-> limpieza/canonicalizacion con OpenAI
-> document_limpio.md + document_metadata.json
-> chunking semantico
-> chunks.json
-> indice BM25 local + indice vectorial OpenAI/Chroma
-> recuperacion hibrida BM25 + embeddings
-> fusion RRF
-> reranking remoto con Jina API opcional/por defecto
-> contexto numerado
-> respuesta final con Ollama
```

## Estructura relevante

```text
src/
  cli.py                         CLI principal de procesado, chunking y pipeline
  config.py                      Configuracion general desde .env
  extraccion_limpieza/           Extraccion PDF, limpieza IA, metadatos, registro y seguridad
  chunking/                      Generacion de chunks.json desde document_limpio.md
  indexing/
    bm25/                        Indice y busqueda BM25 local
    embeddings/                  Embeddings OpenAI y persistencia ChromaDB
  retrieval/
    hybrid/                      Retrieval hibrido, RRF, filtros, reranking, CLI
  generation/
    ollama/                      Cliente Ollama, contexto RAG y formateo de respuestas
prompts/
  page_extraction_prompt.txt     Prompt de extraccion fiel
  document_structure_prompt.txt  Prompt de limpieza/canonicalizacion
PDFs/                            PDFs de entrada
outputs/                         Documentos procesados y chunks
data/indexes/bm25/               Indice BM25 persistido
data/indexes/chroma/             Base Chroma persistente y estadisticas
tests/                           Tests unittest
```

## Requisitos

- Python 3.11 o compatible con las dependencias instaladas.
- Dependencias de `requirements.txt`.
- Clave OpenAI para extraccion, limpieza y embeddings.
- Ollama instalado y arrancado para generacion final.
- Modelo Ollama descargado si se usan `answer`, `answer-chat` o `chat-ui`.
- Ngrok instalado y autenticado si se quiere publicar `chat-ui` fuera de la red local.
- En Windows, los comandos estan pensados para funcionar desde PowerShell.

Instalacion:

```bash
pip install -r requirements.txt
```

Las dependencias principales son `openai`, `pymupdf`, `pydantic`, `rank-bm25` y `chromadb`. El reranking se consume mediante la API HTTPS de Jina y no requiere cargar un modelo local.

## Configuracion

Crea un `.env` a partir de `.env.example` y no publiques secretos. Variables usadas por el codigo:

```env
OPENAI_API_KEY=...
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
OPENAI_EMBEDDING_MODEL=text-embedding-3-large
OPENAI_EMBEDDING_DIMENSIONS=3072
CHROMA_PERSIST_DIR=data/indexes/chroma
CHROMA_COLLECTION_NAME=rag_chunks_openai
EMBEDDING_BATCH_SIZE=64
HYBRID_BM25_TOP_K=40
HYBRID_EMBEDDING_TOP_K=40
HYBRID_FINAL_TOP_K=10
HYBRID_RRF_K=60
RERANK_ENABLED=true
JINA_API_KEY=...
RERANKER_MODEL=jina-reranker-v3
RERANKER_API_URL=https://api.jina.ai/v1/rerank
RERANKER_TIMEOUT_SECONDS=60
RERANK_CANDIDATE_K=30
RERANK_TOP_K=6
OLLAMA_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_TEMPERATURE=0.2
OLLAMA_NUM_CTX=8192
OLLAMA_NUM_PREDICT=900
OLLAMA_TIMEOUT_SECONDS=180
RAG_MAX_CONTEXT_CHARS=18000
RAG_MAX_CHUNK_CHARS=2600
```

Notas:

- `EXTRACTION_MODE` admite `page_image` y `page_pdf`.
- `DEFAULT_SECURITY_LEVEL` debe ser `A`, `B`, `C` o `D`.
- Los aliases aceptados en CLI para seguridad son `public`, `internal`, `confidential` y `restricted`.
- El loader de Ollama usa `OLLAMA_MODEL` si existe; si no existe, el fallback real del loader es `qwen2.5:1.5b`.

## Comandos principales

Procesar un PDF:

```bash
python -m src.cli process-file "PDFs/documento.pdf"
python -m src.cli process-file "PDFs/documento.pdf" --force
python -m src.cli process-file "PDFs/documento.pdf" --security-level D
```

Procesar todos los PDFs configurados:

```bash
python -m src.cli process-all
python -m src.cli process-all --force
```

Generar chunks:

```bash
python -m src.cli chunk-file "outputs/NombreDocumento"
python -m src.cli chunk-file "outputs/NombreDocumento" --force
python -m src.cli chunk-all
python -m src.cli chunk-all --force
```

Ejecutar pipeline general:

```bash
python -m src.cli pipeline
python -m src.cli pipeline --force
python -m src.cli pipeline --skip-bm25
python -m src.cli pipeline --bm25-output data/indexes/bm25
python -m src.cli pipeline --build-embeddings
python -m src.cli pipeline --build-embeddings --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

En el codigo actual, `pipeline` ejecuta `process-all`, `chunk-all` y BM25 salvo que se use `--skip-bm25`. Los embeddings solo se construyen si se pasa `--build-embeddings` y no se pasa `--skip-embeddings`.

## BM25

```bash
python -m src.indexing.bm25.cli index-file --input "outputs/NombreDocumento/chunks.json" --output data/indexes/bm25
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
python -m src.indexing.bm25.cli search --index data/indexes/bm25 --query "que incluye el mantenimiento" --top-k 10
```

BM25 indexa `content_for_bm25`; si falta, usa `content`. El indice genera:

```text
data/indexes/bm25/
  bm25_index.pkl
  bm25_chunks.json
  bm25_config.json
  bm25_stats.json
```

## Embeddings OpenAI + Chroma

```bash
python -m src.indexing.embeddings.cli index-file --input "outputs/NombreDocumento/chunks.json" --persist-dir data/indexes/chroma --collection rag_chunks_openai
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai --replace
python -m src.indexing.embeddings.cli search --persist-dir data/indexes/chroma --collection rag_chunks_openai --query "que derechos tiene el cliente por el contrato de mantenimiento" --top-k 10
python -m src.indexing.embeddings.cli stats --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

El indexador vectorial usa `content_for_embedding`; si falta, usa `content`. Chroma persiste en `data/indexes/chroma/` y ademas escribe `embedding_index_config.json` y `embedding_index_stats.json`.

## Recuperacion hibrida

Buscar con BM25 + embeddings + RRF + reranking mediante Jina API:

```bash
python -m src.retrieval.hybrid.cli search --query "Como se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --bm25-top-k 40 --embedding-top-k 40 --rerank-candidate-k 30 --rerank-top-k 6 --show-fusion-details
```

Buscar sin reranker:

```bash
python -m src.retrieval.hybrid.cli search --query "Como se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --no-rerank --final-top-k 10
```

Chat de retrieval, sin generacion:

```bash
python -m src.retrieval.hybrid.cli chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Batch de preguntas:

```bash
python -m src.retrieval.hybrid.cli batch --questions-file preguntas.txt --output retrieval_batch.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Comparar BM25, embeddings, RRF y reranking:

```bash
python -m src.retrieval.hybrid.cli compare --query "Que derechos tiene el cliente por el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --top-k 5
```

Evaluar dataset manual:

```bash
python -m src.retrieval.hybrid.cli eval --dataset data/evaluation/retrieval_questions.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --rerank-candidate-k 30 --rerank-top-k 6
```

El dataset de evaluacion debe ser JSON y puede usar `expected_chunk_ids` o `expected_source_file`.

## Generacion con Ollama

La generacion final vive en `src/generation/ollama/`. Toma los chunks recuperados por el retriever hibrido, construye contexto numerado `[S1]`, `[S2]`, etc., y pide al modelo que responda solo con la evidencia disponible.

En salida Markdown, `answer` y `answer-chat` imprimen la respuesta de Ollama en streaming y anaden las fuentes al finalizar. La salida JSON espera a tener el `RAGAnswer` completo para emitir JSON valido.

Requisitos:

```bash
ollama pull llama3.1:8b
ollama serve
```

Respuesta unica:

```bash
python -m src.retrieval.hybrid.cli answer --query "Como se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --ollama-model llama3.1:8b
```

Chat RAG con Ollama:

```bash
python -m src.retrieval.hybrid.cli answer-chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Salida JSON:

```bash
python -m src.retrieval.hybrid.cli answer --query "pregunta" --output-format json
```

Interfaz web local tipo chat:

```bash
python -m src.retrieval.hybrid.cli chat-ui --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli chat-ui --host 127.0.0.1 --port 7860 --open-browser
```

Interfaz web publicada con ngrok:

```bash
python -m src.retrieval.hybrid.cli chat-ui --ngrok --host 127.0.0.1 --port 7860 --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Configurar ngrok:

```bash
ngrok config add-authtoken TU_TOKEN_DE_NGROK
```

`chat-ui` levanta una interfaz en el navegador para preguntar al RAG y ver respuesta, fuentes recuperadas, secciones, paginas y puntuaciones. Usa el mismo flujo que `answer-chat`: retrieval hibrido, reranking si esta activado y generacion con Ollama. Con `--ngrok`, el comando arranca el servidor local, lanza `ngrok http`, lee la URL HTTPS desde la API local de ngrok y la muestra por consola. Al pulsar Ctrl+C se detienen tanto el servidor como el tunel.

Opciones utiles de ngrok:

```bash
python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-bin "C:\ruta\ngrok.exe"
python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-region eu
python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-domain tu-dominio.ngrok.app
```

## Artefactos y formatos

Por cada PDF procesado:

```text
outputs/NombreDocumento/
  document_raw.md
  document_limpio.md
  document_metadata.json
  chunks.json
```

`document_raw.md` contiene extraccion por paginas, separadores `---`, comentarios iniciales de metadatos y marcadores como `<!-- page: X -->`.

`document_limpio.md` es Markdown canonico para RAG. Lo genera OpenAI desde el raw y no debe requerir metadatos embebidos.

`document_metadata.json` conserva `document_id`, `source_file`, `normalized_name`, ruta original, hash SHA-256, tamanio, paginas, seguridad, estado de extraccion, limpieza, calidad y, tras chunking, la seccion `chunking`.

`chunks.json` tiene raiz con metadatos del documento y lista `chunks`. Cada chunk contiene:

- `chunk_id`, `document_id`, `source_file`, `file_hash_sha256`
- `pages`, `section_path`
- `content`
- `content_for_embedding`
- `content_for_bm25`
- `security_level`, `security_level_id`
- `token_count`, `char_count`, `should_index`

## Modulos

- `src/extraccion_limpieza/`: calcula hash, evita duplicados mediante registro, extrae paginas con OpenAI, genera raw, limpia con OpenAI y escribe metadatos.
- `src/chunking/`: lee `document_limpio.md` y `document_metadata.json`, parsea Markdown jerarquico, detecta tablas/listas/clausulas/FAQ y genera `chunks.json`.
- `src/indexing/bm25/`: tokenizador espanol simple, construccion/persistencia del indice BM25 y busqueda lexica.
- `src/indexing/embeddings/`: carga chunks, genera embeddings OpenAI por batches, persiste Chroma y recupera resultados vectoriales.
- `src/retrieval/hybrid/`: aplica filtros, ejecuta BM25 y embeddings, fusiona con Reciprocal Rank Fusion, rerankea mediante Jina API y formatea salidas.
- `src/generation/ollama/`: cliente HTTP `/api/chat`, preparacion de contexto con fuentes, prompt RAG y formateo Markdown/JSON.

## Filtros y seguridad

Los niveles son:

```text
A public -> level_id 0
B internal -> level_id 1
C confidential -> level_id 2
D restricted -> level_id 3
```

El retrieval soporta filtros por `document_id`, `source_file`, `chunking_version` y `max_security_level`. El filtro de seguridad se aplica antes cuando es posible y tambien en post-filtrado.

## Tests y validacion

```bash
python -m unittest discover -s tests
python -m compileall src tests
```

Los tests actuales son `unittest` y cubren procesado, metadatos/registro, limpieza, chunking, BM25, embeddings, retrieval hibrido y generacion Ollama con cliente falso.

## Limitaciones conocidas

- El flujo de entrada implementado trabaja con PDFs; no hay ingesta funcional de Word, HTML u otros formatos.
- Extraccion, limpieza y embeddings dependen de OpenAI y requieren red/API key.
- La generacion final requiere Ollama local arrancado y modelo descargado.
- `data/evaluation/retrieval_questions.json` se usa en ejemplos de CLI, pero no existe como dataset confirmado en el arbol inspeccionado.
- El reranker de Jina requiere `JINA_API_KEY`, acceso de red y cuota disponible. La API ofrece un nivel gratuito sujeto a limites; no debe asumirse disponibilidad o uso ilimitados.
- Chroma puede emitir warnings de telemetria durante tests o ejecucion; no implican necesariamente fallo funcional.
- Existen documentos procesados e indices en el workspace actual, pero pueden quedar desactualizados si se cambia chunking, embeddings o filtros.

## Documentacion relacionada

- [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md): traspaso tecnico detallado para continuar el desarrollo.
- [AGENTS.md](AGENTS.md): guia operativa para futuros agentes de codigo.
