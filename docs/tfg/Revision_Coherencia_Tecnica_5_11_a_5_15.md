# Revision de coherencia tecnica 5.11-5.15

Fecha de revision: 2026-06-26.

## 1. Resumen del sistema tecnico descrito

Los apartados 5.11 a 5.15 describen un mismo sistema RAG documental local, centrado en PDFs corporativos. El flujo offline procesa documentos PDF, extrae contenido con OpenAI, genera `document_raw.md`, limpia y normaliza a `document_limpio.md`, conserva metadatos en `document_metadata.json`, segmenta en `chunks.json`, construye un indice BM25 sobre `content_for_bm25` y una coleccion Chroma con embeddings OpenAI generados desde `content_for_embedding`.

El flujo online recibe una pregunta desde CLI, chat interactivo o interfaz web local. `HybridRetriever` ejecuta BM25 y busqueda vectorial, aplica filtros explicitos por metadatos y nivel maximo de seguridad, fusiona rankings mediante RRF, puede reordenar candidatos con BGE y entrega resultados trazables a `OllamaRAGGenerator`. La generacion final usa Ollama `/api/chat`, construye contexto con fuentes `[S1]`, `[S2]`, etc., y devuelve una respuesta con referencias. El sistema no implementa ingesta no PDF, agentes funcionales, consultas SQL corporativas, autenticacion por usuario, roles, sesiones, auditoria completa ni despliegue productivo.

## 2. Matriz de coherencia

| Elemento tecnico | 5.11 Arquitectura | 5.12 Tecnologias | 5.13 Requisitos | 5.14 Diseno | 5.15 Datos | Estado de coherencia | Evidencia del repositorio | Accion propuesta |
| ---------------- | ----------------- | ---------------- | --------------- | ----------- | ---------- | -------------------- | ------------------------- | ---------------- |
| Alcance RAG documental PDF | Define sistema RAG documental para PDFs, no plataforma productiva. | Declara PDF como entrada funcional y descarta OCR local/multiformato. | RF-01 y RX-04 separan PDF implementado e ingesta multiformato fuera de alcance. | Flujo de indexacion parte de `*.pdf`. | Ciclo de vida comienza en PDF original. | Coherente. | `src/cli.py`, `pdf_utils.py`, `PDFs/`, `outputs/`. | No modificar. |
| Separacion offline/online | Diferencia preparacion documental y consulta. | Justifica ejecucion previa de fases costosas. | RNF-04, RF-23 y restricciones exigen indices previos. | Principio de diseno y flujos dinamicos. | Persistencia desacopla datos offline de consulta. | Coherente con matiz. | `src/cli.py`, `src/retrieval/hybrid/retriever.py`, docs 08. | Matizar que Chroma se genera cuando se ejecuta indexacion vectorial; el pipeline principal solo la construye con `--build-embeddings`. |
| Artefactos documentales | `document_raw.md`, `document_limpio.md`, `document_metadata.json`, `chunks.json`. | Markdown estructurado como representacion intermedia. | RF-03 a RF-07 y RNF-02. | Contratos entre fases. | Ciclo de vida y tabla de trazabilidad. | Coherente. | `AGENTS.md`, `processor.py`, `chunker.py`, artefactos en `outputs/`. | No modificar. |
| Metadatos y trazabilidad | Menciona hash, documentos, secciones, paginas y fuentes. | Justifica Pydantic, Markdown y metadatos. | RF-05, RF-06, RF-17, RNF-03. | Define campos de documento, chunk y resultados. | Desarrolla metadata documental, registro y fuentes. | Coherente. | `metadata.py`, `registry.py`, `chunks.json`, `context.py`. | No modificar; conservar matiz de paginas vacias. |
| BM25 | Indice local sobre `content_for_bm25`. | `rank-bm25` / fallback local y tokenizador. | RF-08, RF-09, RF-14. | Modulo, contrato y flujo de consulta. | Indice persistido y tabla de trazabilidad. | Coherente. | `src/indexing/bm25/`, `bm25_config.json`, `bm25_stats.json`. | No modificar. |
| Embeddings y Chroma | OpenAI embeddings + Chroma local. | `text-embedding-3-large`, 3072 dimensiones, ChromaDB. | RF-10 a RF-12. | Indexacion vectorial y contrato Chroma. | Base vectorial y persistencia. | Importante: pequena imprecision en 5.15. | `EmbeddingIndexer` vectoriza `content_for_embedding`, pero `collection.upsert` guarda `documents=[chunk.content]`. | Corregir 5.15 para no decir que `content_for_embedding` es el documento almacenado en Chroma. |
| Recuperacion hibrida y RRF | BM25 + Chroma, fusion por `chunk_id`. | RRF como algoritmo propio. | RF-13, RF-14. | Flujo secuencial BM25->embedding->RRF. | Resultados transitorios y fusion. | Coherente. | `HybridRetriever.search()`, `rrf.py`, tests. | No modificar. |
| Reranking BGE | Integrado, impacto no cuantificado. | FlagEmbedding + modelo configurable. | RF-15 y RNF-07. | BGEReranker y reranker determinista de pruebas. | Resultados pueden incluir campos de rerank. | Coherente. | `reranker.py`, `.env.example`, tests. | No modificar; mantener "mejora pendiente de evaluacion". |
| Generacion con Ollama | Consume resultados hibridos, no PDFs. | Ollama local/compatible mediante `/api/chat`. | RF-18. | `OllamaRAGGenerator`, contexto y streaming CLI. | Respuesta y fuentes como datos transitorios. | Coherente. | `src/generation/ollama/`, `src/retrieval/hybrid/cli.py`. | No modificar. |
| Interfaz web y ngrok | UI local y ngrok temporal. | ThreadingHTTPServer, HTML/CSS/JS, ngrok parcial. | RF-20, RF-21, RX-03. | `ChatUIApp`, `POST /api/answer`. | Seguridad y exposicion remota limitadas. | Coherente. | `chat_ui.py`, `ngrok.py`, tests. | No modificar. |
| Seguridad y permisos | Filtrado por metadatos, sin usuarios. | No presenta autenticacion ni roles. | RF-16, RNF-09, RX-02. | Filtros explicitos y postfiltros. | Niveles A-D, secretos por entorno, limitaciones. | Coherente. | `security.py`, `filters.py`, `.env.example`. | No modificar. |
| Evaluacion y pruebas | Componente parcial por falta de dataset. | `unittest` como tecnologia de pruebas. | RF-22, RNF-07, RNF-08. | Diagnostico y tests como observabilidad local. | No hay dataset estable bajo `data/evaluation/`. | Coherente. | `tests/`, `diagnostics.py`, ausencia de `data/evaluation/`. | No modificar; no adelantar 5.16. |
| Reprocesamiento e integridad | Persistencia y regeneracion de indices. | Chroma y BM25 deben reconstruirse ante cambios. | RF-02, RF-23. | `--force`, `--replace`, sin manifest global. | Hash, duplicados, reconstruccion manual. | Coherente con matiz. | `registry.py`, `BM25Indexer`, `EmbeddingIndexer`, docs 08. | Matizar en 5.15 que el desacoplamiento vectorial evita recalcular embeddings de chunks, pero la busqueda online sigue generando embedding de query. |
| Servicios externos y privacidad | OpenAI/Ollama/ngrok delimitados. | Coste, latencia, disponibilidad y privacidad descritos. | Restricciones 5.13.4. | Clientes separados. | Seguridad y privacidad por fase. | Menor: lenguaje mejorable. | `openai_client.py`, `OpenAIEmbeddingClient`, `OllamaClient`, `ngrok.py`. | Reformular "representaciones semanticas de alta calidad" para evitar superioridad no evaluada. |

## 3. Contradicciones detectadas

### Criticas

No se han detectado contradicciones criticas entre 5.11 y 5.15. Ningun apartado presenta como implementados agentes, autenticacion por usuario, ingesta multiformato, despliegue productivo, nDCG o evaluacion final con dataset estable.

### Importantes

1. **Persistencia Chroma y campo almacenado.** En 5.15 la tabla indica que `content_for_embedding` queda como "documento almacenado en Chroma". El codigo usa `content_for_embedding` para generar vectores, pero `collection.upsert()` almacena `chunk.content` en `documents`. Accion: reformular 5.15 para distinguir texto vectorizado y contenido visible almacenado.
2. **Desacoplamiento de embeddings.** 5.15 afirma que Chroma desacopla la consulta online de la generacion de embeddings. Esto es correcto para embeddings de chunks, pero la busqueda vectorial online sigue generando el embedding de la pregunta con OpenAI. Accion: matizar.

### Menores

1. **OpenAI embeddings como "alta calidad".** 5.12 atribuye a OpenAI representaciones semanticas de alta calidad. No hay benchmark local que lo demuestre. Accion: sustituir por una formulacion verificable: "representaciones semanticas configuradas para recuperacion".
2. **Salida offline con Chroma.** 5.11 presenta `data/indexes/chroma/` como salida final del flujo offline. Es correcto para el sistema preparado y para los artefactos observados, pero el comando `pipeline` solo construye embeddings si se usa `--build-embeddings`. Accion: matizar "cuando se ejecuta la indexacion vectorial".
3. **Repeticion controlada de limitaciones.** Varios apartados repiten ausencia de usuarios, roles, despliegue productivo y dataset estable. La repeticion esta justificada por la funcion de cada apartado, pero conviene no ampliarla mas.

## 4. Afirmaciones no verificables o insuficientemente respaldadas

- No hay evidencia experimental para cuantificar mejora de la recuperacion hibrida, RRF o reranking BGE; los apartados ya lo matizan correctamente.
- No hay confirmacion externa sobre politica real de niveles A-D; los apartados la tratan como metadata y filtro tecnico.
- No hay confirmacion del modelo Ollama operativo final; los apartados lo tratan como configurable.
- No hay dataset estable bajo `data/evaluation/`; los apartados no presentan metricas finales.
- La disponibilidad real de GPU/CUDA no esta confirmada; 5.12 no la impone como requisito universal.

## 5. Repeticiones innecesarias entre apartados

- La ausencia de autenticacion, usuarios, roles, sesiones y despliegue productivo aparece en 5.11, 5.12, 5.13, 5.14 y 5.15. No se considera innecesaria en su totalidad porque es una limitacion transversal critica, pero no debe ampliarse con mas detalle fuera de seguridad, requisitos o interfaz.
- La separacion offline/online se repite en 5.11, 5.12, 5.14 y 5.15. La repeticion es funcional: arquitectura, justificacion tecnologica, diseno y datos requieren ese eje. No se propone eliminarla.
- La falta de dataset estable se menciona en arquitectura, requisitos, diseno y datos. Es coherente con el riesgo de no afirmar metricas; no se propone eliminarla.

## 6. Propuesta concreta de correccion por apartado

- **5.11 Arquitectura:** matizar que `data/indexes/chroma/` forma parte de la salida del flujo offline cuando se ejecuta la indexacion vectorial o cuando el sistema esta preparado para recuperacion hibrida, evitando sugerir que el comando `pipeline` siempre la construye.
- **5.12 Tecnologias:** reformular la frase sobre OpenAI embeddings para no atribuir "alta calidad" sin benchmark local.
- **5.13 Requisitos:** no requiere cambios. Los requisitos reflejan estados implementado, parcial y fuera de alcance de forma coherente.
- **5.14 Diseno:** no requiere cambios. Desarrolla internamente 5.11 sin inventar modulos.
- **5.15 Datos:** corregir la fila y texto sobre Chroma: `content_for_embedding` se usa para generar embeddings, mientras Chroma almacena vectores, metadata y contenido visible del chunk; ademas, la consulta online sigue generando el embedding de la pregunta.

## 7. Elementos que no deben modificarse

- Delimitacion PDF como entrada funcional.
- Contratos `document_raw.md`, `document_limpio.md`, `document_metadata.json` y `chunks.json`.
- Campos principales de chunk y resultados de retrieval.
- Estado de BM25, OpenAI embeddings, Chroma, RRF, BGE, Ollama, UI local y ngrok.
- Clasificacion de seguridad A-D como metadata y filtro tecnico.
- Ausencia de agentes funcionales, BD corporativa, usuarios, roles, sesiones y despliegue productivo.
- Falta de dataset estable y resultados experimentales globales.
- Marcadores de figuras y diagramas Mermaid ya creados.

## 8. Preguntas pendientes para el autor

No se han detectado nuevas preguntas imprescindibles para la coherencia tecnica de 5.11-5.15. Siguen vigentes las ya recogidas en `docs/tfg/Pendientes_Memoria_TFG.md`: politica real de niveles A-D, tratamiento de documentos sensibles, modelo Ollama final, estado operativo de ngrok, resultados de tests/pruebas manuales y dataset de evaluacion si existiera.
