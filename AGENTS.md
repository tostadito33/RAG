# AGENTS.md

Operational guide for coding agents working on this repository.

## Purpose

This repository implements a corporate RAG pipeline for PDF documents. The current code processes PDFs into clean Markdown, chunks them, indexes them with BM25 and OpenAI/Chroma embeddings, performs hybrid retrieval with RRF and Jina API reranking, and generates grounded answers with OpenAI.

The priority is retrieval quality, traceability, and compatibility between pipeline phases.

## Module Map

- `src/cli.py`: main CLI for `process-file`, `process-all`, `chunk-file`, `chunk-all`, and `pipeline`.
- `src/config.py`: global settings loaded from `.env`.
- `src/extraccion_limpieza/`: PDF extraction, OpenAI cleaning, metadata, registry, security, validation.
- `src/chunking/`: `document_limpio.md` + `document_metadata.json` to `chunks.json`.
- `src/indexing/bm25/`: local BM25 index and retriever.
- `src/indexing/embeddings/`: OpenAI embeddings, Chroma persistence, vector retriever.
- `src/retrieval/hybrid/`: filters, BM25 + embedding search, RRF, reranking, diagnostics, CLI.
- `src/generation/openai/`: OpenAI Responses client, evidence context, RAG answer generation.
- `prompts/`: OpenAI prompts for extraction and cleaning.
- `tests/`: `unittest` tests.

There is no functional `src/agents/` module in the current code.

## Stable Contracts

Do not rename or reshape these files without updating every downstream consumer:

```text
document_raw.md
document_limpio.md
document_metadata.json
chunks.json
```

Phase dependencies:

- Chunking reads `document_limpio.md` and `document_metadata.json`.
- BM25 reads `chunks.json`, primarily `content_for_bm25`.
- Embeddings read `chunks.json`, primarily `content_for_embedding`.
- Hybrid retrieval requires both BM25 and Chroma indexes.
- OpenAI generation consumes hybrid retrieval results, not PDFs or raw Markdown.

## Before Changing a Phase

Extraction/cleaning:

- Read `src/cli.py`, `src/config.py`, `src/extraccion_limpieza/processor.py`, `openai_client.py`, `metadata.py`, `registry.py`, `security.py`, `validation.py`, and both prompt files.
- Check tests: `test_processor.py`, `test_cleaner.py`, `test_extraction_cleaning_validation.py`, `test_metadata_registry.py`.

Chunking:

- Read `src/chunking/chunker.py`.
- Check `tests/test_chunking.py`.
- Inspect a real `outputs/*/chunks.json` before changing schema.

BM25:

- Read `src/indexing/bm25/builder.py`, `retriever.py`, `tokenizer.py`, `storage.py`, `cli.py`.
- Check `tests/test_bm25_indexing.py`.

Embeddings:

- Read `src/indexing/embeddings/builder.py`, `chunk_loader.py`, `retriever.py`, `storage.py`, `openai_client.py`, `cli.py`.
- Check `tests/test_embedding_indexing.py`.

Hybrid retrieval:

- Read `src/retrieval/hybrid/retriever.py`, `rrf.py`, `reranker.py`, `filters.py`, `diagnostics.py`, `formatter.py`, `cli.py`.
- Check `tests/test_hybrid_retrieval.py`.

Generation:

- Read `src/generation/openai/config.py`, `client.py`, `context.py`, `generator.py`, `formatter.py`.
- Check `tests/test_openai_generation.py`.

Documentation-only work:

- Do not modify code, prompts, tests, `.env.example`, generated outputs, or indexes.

## Coding Conventions

- Use type hints in new code.
- Use `logging` inside library modules.
- Use `print` only for clear CLI output.
- Keep modules separated by phase.
- Prefer existing schemas and result formats.
- Keep paths compatible with Windows and PowerShell.
- Load environment through existing config loaders.
- Do not expose `.env` values or secrets.
- Use structured JSON parsing/writing for JSON artifacts.
- Preserve Markdown/JSON contracts exactly unless the user explicitly approves a breaking change.

## Data and Metadata Rules

`document_metadata.json` owns document metadata. Do not make `document_limpio.md` depend on frontmatter or embedded metadata.

Each chunk should preserve:

- `chunk_id`
- `document_id`
- `source_file`
- `file_hash_sha256`
- `pages`
- `section_path`
- `content`
- `content_for_embedding`
- `content_for_bm25`
- `security_level`
- `security_level_id`
- `token_count`
- `char_count`
- `should_index`

Retrieval results should preserve common keys:

- `chunk_id`, `document_id`, `source_file`, `content`
- `score`, `rank`, `retriever`
- `metadata`

RRF may add `fusion`; reranking may add `rerank`, `reranker_score`, `rrf_score`, `bm25_rank`, `embedding_rank`.

## CLI Rules

Do not break existing commands:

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

If adding CLI options, keep defaults backward compatible and document them.

## Validation Commands

Run at least:

```bash
python -m compileall src tests
python -m unittest discover -s tests
```

For narrow changes, also run the relevant test module through discovery, for example:

```bash
python -m unittest discover -s tests -p test_hybrid_retrieval.py
```

## Safe Artifact Handling

Generated artifacts can be expensive or stateful. Avoid unnecessary changes to:

- `outputs/`
- `data/indexes/bm25/`
- `data/indexes/chroma/`
- `.env`

Do not delete or replace indexes without explicit user confirmation.

Use `--force` only when the user understands it can overwrite processed document outputs.

Use `--replace` for Chroma only when rebuilding the collection intentionally.

If a schema change affects `chunks.json`, tell the user that BM25 and Chroma should be rebuilt.

## Actions to Avoid

- Do not expose API keys, tokens, `.env` contents, or credentials.
- Do not introduce heavy dependencies unless clearly needed.
- Do not reintroduce blocking critical-token validation without confirming the goal.
- Do not make BM25 call embeddings or embeddings call BM25.
- Do not make generation read raw PDFs or `document_raw.md`.
- Do not silently change security semantics.
- Do not remove traceability fields from chunks or retrieval results.
- Do not assume documentation is current; inspect code first.
- Do not document nonexistent folders or commands as functional.

## Adding or Modifying a Pipeline Phase

Recommended procedure:

1. Identify the phase boundary and its input/output contract.
2. Read the upstream producer and downstream consumers.
3. Preserve existing file names and core JSON keys when possible.
4. Add focused validations with actionable error messages.
5. Add or update tests for the changed contract.
6. Update README, PROJECT_HANDOFF, and this file if commands or architecture change.
7. Run compile and relevant tests.
8. Tell the user whether existing indexes or outputs need regeneration.

## Implemented vs Pending

Implemented in code:

- PDF extraction with OpenAI.
- OpenAI cleaning/canonicalization.
- Document registry by SHA-256.
- Chunking to `chunks.json`.
- BM25 index/search.
- OpenAI embeddings + Chroma index/search.
- Hybrid retrieval with RRF.
- Jina API reranking.
- Retrieval diagnostics with hit@k and MRR.
- OpenAI Responses answer generation.
- Unit tests with `unittest`.

Not confirmed or pending:

- Non-PDF ingestion.
- Stable evaluation dataset under `data/evaluation/`.
- Advanced metrics such as nDCG.
- Functional agent framework under `src/agents/`.
- General repair of mojibake in existing generated artifacts.

## Final Checklist

Before finishing a change:

- The changed phase still consumes and produces the expected contract.
- Downstream phases are not broken.
- CLI commands still parse.
- Tests and/or compile checks ran, or the reason for not running them is stated.
- Generated outputs and indexes were not modified accidentally.
- Secrets were not read into documentation or responses.
- Documentation is updated if behavior, commands, configuration, or formats changed.
