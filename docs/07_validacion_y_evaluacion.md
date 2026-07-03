# 07. Validacion y evaluacion

## 1. Introduccion

La validacion y la evaluacion cumplen funciones distintas en un sistema RAG corporativo. Validar significa comprobar que el software ejecuta correctamente, que los artefactos se generan con el formato esperado, que los indices pueden construirse y consultarse, y que los contratos entre fases no se rompen. Evaluar significa medir o juzgar si el sistema recupera la evidencia adecuada y si las respuestas generadas son correctas, completas, utiles y fundamentadas en los documentos.

Esta diferencia es esencial. Un pipeline puede pasar todos sus tests funcionales y, aun asi, recuperar chunks poco relevantes para una pregunta real. Tambien puede generar una respuesta fluida que no este suficientemente respaldada por el contexto. Por ello, la evaluacion rigurosa de un RAG debe cubrir tanto la ejecucion tecnica como la calidad documental, la calidad de chunks, la indexacion, el retrieval y la generacion final.

En este proyecto, la validacion automatizada esta organizada principalmente mediante tests `unittest` en `tests/`. Tambien existen validaciones de ejecucion dentro del codigo, como cancelacion de extraccion cuando fallan todas las paginas, validacion de campos y tamanos en chunking, omision de chunks invalidos durante indexacion, filtros de seguridad en retrieval y fallback de generacion cuando no hay contexto suficiente. La evaluacion cuantitativa de retrieval existe a nivel de codigo mediante hit@k y MRR en `src/retrieval/hybrid/diagnostics.py`, pero no se ha encontrado un dataset estable bajo `data/evaluation/` en el estado actual del repositorio.

Evaluar solo la respuesta final seria metodologicamente insuficiente. Si una respuesta falla, el error puede haberse originado en la extraccion, en la limpieza, en el chunking, en BM25, en embeddings, en RRF, en reranking, en el prompt o en el modelo generativo. La arquitectura del repositorio permite inspeccionar cada fase mediante artefactos trazables: `document_raw.md`, `document_limpio.md`, `document_metadata.json`, `chunks.json`, indices BM25, base Chroma, resultados de retrieval y respuestas con fuentes.

## 2. Objetivos funcionales de validacion y evaluacion

La estrategia existente permite sostener los siguientes objetivos verificados:

| Objetivo | Evidencia | Fallo que intenta prevenir |
| --- | --- | --- |
| Verificar que el procesado genera los archivos esperados | `tests/test_processor.py` | Salidas inesperadas, artefactos intermedios persistidos o metadatos incompletos. |
| Evitar limpieza de documentos sin extraccion valida | `validate_extraction_result` | Generar `document_limpio.md` desde contenido vacio o con demasiadas paginas fallidas. |
| Comprobar preservacion de tokens criticos en limpieza auxiliar | `tests/test_cleaner.py` | Perdida de emails, URLs, fechas, porcentajes o codigos. |
| Validar metadatos, hash y registro | `tests/test_metadata_registry.py` | Duplicados no detectados, niveles de seguridad invalidos o corrupcion del registro. |
| Verificar generacion de `chunks.json` | `tests/test_chunking.py` | Chunks vacios, perdida de metadatos o modificacion accidental del Markdown limpio. |
| Comprobar indexacion BM25 | `tests/test_bm25_indexing.py` | Indices no persistidos, chunks invalidos indexados o busqueda con formato incorrecto. |
| Comprobar indexacion vectorial | `tests/test_embedding_indexing.py` | Metadatos incompatibles con Chroma, embeddings no persistidos o formato de resultado incorrecto. |
| Validar fusion, filtros y reranking | `tests/test_hybrid_retrieval.py` | Duplicados, filtros de seguridad incorrectos, perdida de trazabilidad o orden incorrecto. |
| Verificar contexto y formato de generacion | `tests/test_ollama_generation.py` | Respuesta sin fuentes, llamada al modelo sin contexto o prompt sin instrucciones de grounding. |
| Calcular metricas de retrieval si existe dataset | `src/retrieval/hybrid/diagnostics.py` | Ajustar retrieval sin una medicion reproducible. |
| Inspeccionar resultados manualmente | CLI `search`, `chat`, `batch`, `compare` | Detectar falsos positivos, ruido documental o problemas de ranking. |

Estos objetivos verifican compatibilidad y comportamiento funcional. No demuestran por si solos que el sistema tenga una precision, recall o calidad de respuesta determinada sobre el corpus completo.

## 3. Ubicacion de la evaluacion dentro del ciclo de vida del RAG

```text
Documentos fuente PDF
    ->
Extraccion con OpenAI
    ->
Validacion de paginas fallidas, metadatos y artefactos
    ->
Limpieza/canonicalizacion
    ->
Revision de document_limpio.md y metadatos de calidad
    ->
Chunking
    ->
Validacion de chunks, campos, tamanos y secciones
    ->
Indexacion BM25 y vectorial
    ->
Estadisticas, persistencia y pruebas de consulta
    ->
Retrieval hibrido
    ->
RRF, filtros, reranking, diagnostics hit@k/MRR si hay dataset
    ->
Generacion con Ollama
    ->
Validacion de contexto, fuentes y fallback sin evidencia
```

Fases con validacion real:

| Fase | Validacion automatizada | Validacion en ejecucion | Evaluacion de calidad |
| --- | --- | --- | --- |
| Extraccion | Parcial, con cliente simulado y PDF temporal. | Paginas fallidas, ratio maximo, cancelacion si todas fallan. | Revision manual de `document_raw.md`; no hay metrica de OCR/extraccion. |
| Limpieza | Tests sobre limpiador determinista auxiliar y procesador. | Metadatos de calidad derivados de `CleaningReport`. | Revision manual de `document_limpio.md`; no hay benchmark automatico. |
| Chunking | Tests unitarios sobre generacion y estructura. | Warnings por campos obligatorios y chunks grandes. | Inspeccion manual de `chunks.json`. |
| BM25 | Tests de tokenizador, build, save, load, search. | Stats y omision de chunks invalidos. | Busquedas manuales; sin precision/recall automatico salvo diagnostics con dataset externo. |
| Embeddings | Tests con cliente falso y Chroma temporal. | Stats, flags de calidad, reintentos en OpenAI. | Busquedas manuales; sin dataset presente. |
| Retrieval hibrido | Tests de RRF, filtros, reranking y metricas. | Diagnostics de tiempos y warnings; CLI `eval`. | Hit@k/MRR implementados, pero falta dataset real en `data/evaluation/`. |
| Generacion | Tests con cliente falso. | Fallback sin contexto y errores Ollama. | No hay evaluacion automatica de factualidad, groundedness ni citas. |

Los problemas se detectan por fallo de test, excepcion de ejecucion, warnings en metadatos o inspeccion de artefactos. El repositorio no contiene una pipeline CI/CD verificada ni informes persistidos de evaluacion de respuestas.

## 4. Organizacion del codigo y artefactos de evaluacion

| Componente o artefacto | Ruta | Tipo de validacion | Objetivo | Entrada | Salida |
| --- | --- | --- | --- | --- | --- |
| Suite de tests | `tests/` | Automatizada con `unittest` | Validar contratos por modulo. | Casos sinteticos y temporales. | Exito/fallo de tests. |
| Validacion de extraccion | `src/extraccion_limpieza/validation.py` | Runtime | Evitar limpieza si la extraccion es inviable. | Total paginas, paginas extraidas, paginas fallidas. | Warnings o `RuntimeError`. |
| Procesador documental | `src/extraccion_limpieza/processor.py` | Runtime y tests | Generar raw, limpio y metadata. | PDF, settings, prompts. | `document_raw.md`, `document_limpio.md`, `document_metadata.json`. |
| Limpiador auxiliar | `src/extraccion_limpieza/cleaner.py` | Tests unitarios | Reparar Markdown y preservar tokens criticos. | Markdown raw sintetico. | Markdown limpio y `CleaningReport`. |
| Chunker | `src/chunking/chunker.py` | Runtime y tests | Crear `chunks.json` estable. | `document_limpio.md`, `document_metadata.json`. | Chunks, warnings y metadata actualizada. |
| BM25 indexer | `src/indexing/bm25/builder.py` | Runtime y tests | Indexar chunks y escribir estadisticas. | `chunks.json`. | `bm25_index.pkl`, `bm25_chunks.json`, `bm25_config.json`, `bm25_stats.json`. |
| Embedding indexer | `src/indexing/embeddings/builder.py` | Runtime y tests | Crear embeddings y persistir Chroma. | `chunks.json`. | Chroma, `embedding_index_config.json`, `embedding_index_stats.json`. |
| Diagnostics retrieval | `src/retrieval/hybrid/diagnostics.py` | Evaluacion cuantitativa implementada | Calcular hit@k y MRR. | Dataset JSON con queries y ground truth. | Diccionario JSON de metricas. |
| CLI retrieval | `src/retrieval/hybrid/cli.py` | Evaluacion manual y cuantitativa | Buscar, comparar, batch y evaluar. | Query, indices, filtros, dataset. | JSON, pretty, chunks o metricas. |
| Preguntas manuales | `preguntas.txt` | Inspeccion manual | Ejecutar batch de consultas. | Lista de preguntas sin ground truth. | Resultados si se ejecuta `batch`. |
| Estadisticas BM25 | `data/indexes/bm25/bm25_stats.json` | Artefacto operativo | Auditar indexacion actual. | Indice construido. | Conteos, versiones, tiempos. |
| Estadisticas embeddings | `data/indexes/chroma/embedding_index_stats.json` | Artefacto operativo | Auditar indexacion vectorial actual. | Indice construido. | Conteos, modelo, dimensiones, tiempos. |
| Documentacion previa | `docs/01` a `docs/06` | Validacion documental | Registrar contratos y limitaciones. | Codigo y artefactos. | Documentacion tecnica. |

No se ha encontrado configuracion CI/CD propia en `.github/`, GitLab CI, Jenkinsfile o equivalente. Tampoco se han encontrado informes de benchmark, CSV de resultados, datasets de ground truth ni evaluaciones de generacion persistidas.

## 5. Estrategia de validacion por fases

### 5.1 Validacion de extraccion y limpieza

La extraccion se valida en ejecucion mediante `validate_extraction_result`. Esta funcion:

- lanza error si el PDF no tiene paginas procesables;
- lanza error si no se extrajo ninguna pagina;
- lanza error si el ratio de paginas fallidas supera `MAX_FAILED_PAGE_RATIO`;
- devuelve un warning si hay paginas fallidas pero dentro del umbral.

`DocumentProcessor.process_file` calcula SHA-256, consulta `document_registry.json`, evita duplicados si `SKIP_DUPLICATES=true`, extrae paginas, escribe `document_raw.md`, limpia con OpenAI, escribe `document_limpio.md`, completa `document_metadata.json` y actualiza el registro.

Los tests de procesador verifican que:

- solo se generan `document_raw.md`, `document_limpio.md` y `document_metadata.json`;
- se conserva un unico H1 en el documento limpio;
- se preservan tokens criticos en un caso sintetico;
- no se introducen secciones artificiales como resumen global;
- los duplicados se saltan y `force=True` reprocesa;
- si fallan todas las paginas no se genera documento limpio;
- la limpieza de documentos grandes se divide en batches.

El modulo `cleaner.py` tiene validaciones mas detalladas de Markdown y tokens criticos, cubiertas por `tests/test_cleaner.py`. Sin embargo, segun `PROJECT_HANDOFF.md` y el flujo actual de `processor.py`, el pipeline principal usa canonicalizacion directa con OpenAI; no aplica de forma general una validacion bloqueante de tokens criticos entre raw y limpio. Por tanto, la calidad de limpieza se revisa principalmente mediante artefactos y metadatos, no mediante una metrica automatica de fidelidad.

Fallos que esta fase intenta detectar:

- documentos vacios;
- perdida de datos criticos en limpieza auxiliar;
- headers, footers o ruido visual mal gestionados;
- metadatos incompletos;
- duplicados;
- extracciones parciales por encima del umbral aceptado.

Si esta fase falla, el retrieval posterior indexara texto incompleto, ruidoso o mal estructurado.

### 5.2 Validacion de chunking

El chunking se valida en `src/chunking/chunker.py` y `tests/test_chunking.py`. El codigo comprueba la existencia de `document_limpio.md` y `document_metadata.json`, genera `chunks.json`, actualiza `document_metadata.json` con una seccion `chunking`, y valida campos obligatorios.

Mecanismos implementados:

- error accionable si falta `document_limpio.md`;
- omision si `chunks.json` ya existe y no se usa `force`;
- preservacion de `document_limpio.md` sin modificarlo;
- campos obligatorios: `chunk_id`, `document_id`, `source_file`, `section_path`, `content`, `content_for_embedding`, `content_for_bm25`, `security_level`;
- warnings si un chunk supera `CHUNK_MAX_TOKENS`;
- deteccion de tokens criticos no presentes en chunks mediante `_validate_chunks`;
- splitting por tablas, listas y texto largo;
- fusion de bloques pequenos con la misma seccion;
- actualizacion de estadisticas de chunking en metadata.

Los tests comprueban generacion, skip sin force, procesamiento de varias carpetas, tratamiento de clausulas legales/FAQ/tablas grandes y fusion de bloques pequenos.

Evaluar cualitativamente un chunk requiere inspeccionar si mantiene contexto suficiente, si la `section_path` ayuda a interpretarlo, si no mezcla secciones incompatibles y si el contenido es recuperable por BM25 y embeddings. Esta evaluacion manual no esta formalizada con una escala ni dataset.

### 5.3 Validacion de indexacion BM25

BM25 se valida por tests y por estadisticas persistidas. `BM25Indexer` carga `chunks.json`, omite chunks no indexables, tokeniza con `SpanishBM25Tokenizer`, construye el indice y escribe cuatro archivos:

```text
data/indexes/bm25/
  bm25_index.pkl
  bm25_chunks.json
  bm25_config.json
  bm25_stats.json
```

Validaciones reales:

- `load_chunks_file` acepta raiz con `chunks` o lista directa;
- rechaza JSON con forma inesperada;
- omite `should_index=false`;
- omite contenido vacio;
- omite textos bajo `min_chars` o `min_tokens`;
- exige `chunk_id`;
- lanza error si no hay chunks validos;
- persiste configuracion y estadisticas;
- `BM25Retriever.load` carga el indice persistido;
- `BM25Retriever.search` devuelve formato comun con `score`, `rank`, `retriever` y `metadata`.

El artefacto actual `bm25_stats.json` registra, entre otros datos, `index_version`, `field_used`, `tokenizer_version`, `num_chunks_total`, `num_chunks_indexed`, `num_chunks_skipped`, `source_files`, token counts y `elapsed_seconds`. En el estado inspeccionado contiene 2913 chunks totales e indexados, sin chunks omitidos. Estos valores describen la indexacion local existente; no son una metrica de calidad de retrieval.

### 5.4 Validacion de embeddings y base vectorial

La indexacion vectorial se valida con tests que usan un cliente falso de embeddings y una persistencia temporal de Chroma. El codigo real usa `OpenAIEmbeddingClient`, genera embeddings por batches, reintenta hasta tres veces por batch y persiste en Chroma.

Mecanismos reales:

- `load_chunks_from_file` y `load_chunks_from_directory` cargan `chunks.json`;
- se omiten chunks sin `chunk_id`, duplicados, sin texto de embedding o marcados `should_index=false`;
- si falta `content_for_embedding`, se usa `content` como fallback y se anade `missing_content_for_embedding`;
- se serializan listas y diccionarios para Chroma con `to_chroma_metadata`;
- se parsean campos JSON al recuperar resultados;
- se escriben `embedding_index_config.json` y `embedding_index_stats.json`;
- se controla que OpenAI devuelva tantos embeddings como textos;
- `EmbeddingRetriever.search` devuelve `score`, `rank`, `retriever="embedding"` y metadatos normalizados.

El artefacto actual `embedding_index_stats.json` registra 109 ficheros procesados, 2913 chunks totales e indexados, 0 omitidos, modelo `text-embedding-3-large`, 3072 dimensiones y `elapsed_seconds` de la indexacion. De nuevo, estos datos verifican construccion e inventario del indice; no equivalen a precision semantica ni calidad de respuesta.

### 5.5 Validacion de retrieval hibrido

La validacion de retrieval cubre RRF, filtros, seguridad, reranking y metricas. En `tests/test_hybrid_retrieval.py` se verifica que:

- RRF promociona chunks presentes en BM25 y embeddings;
- RRF conserva resultados de un solo recuperador y no suma scores brutos;
- los filtros por `source_file` y `max_security_level` se aplican;
- los resultados sin nivel de seguridad se excluyen cuando se exige un maximo;
- `evaluate_results` calcula hit@k y MRR;
- `DeterministicReranker` promociona evidencia lexica;
- `JinaReranker` reordena por el score devuelto por la API, conserva trazabilidad y valida indices y puntuaciones;
- se aplica compatibilidad al tokenizer del reranker cuando falta `prepare_for_model`.

`HybridRetriever.search` registra diagnostics internos con conteos y tiempos: `bm25_count`, `embedding_count`, `hybrid_count`, `reranked_count`, `warnings` y `timings`. Esos diagnostics no se imprimen automaticamente en todos los formatos, pero quedan en `last_diagnostics`.

La inspeccion manual se apoya en comandos CLI:

- `search` para ver resultados finales;
- `chat` para consultas interactivas sin generacion;
- `batch` para ejecutar muchas preguntas desde `preguntas.txt`;
- `compare` para contrastar BM25, embeddings, RRF y reranking.

### 5.6 Validacion de generacion y respuesta

La generacion se valida mediante tests con cliente falso, sin llamar a Ollama real. `tests/test_ollama_generation.py` comprueba que:

- el contexto numera fuentes como `[S1]`, `[S2]`;
- se preservan paginas y secciones;
- el prompt contiene instrucciones de grounding;
- el generador no llama al modelo si no hay contexto;
- el formateador Markdown lista fuentes y chunk.

Validaciones runtime:

- pregunta vacia produce `ValueError`;
- contexto sin fuentes produce respuesta fija de contexto insuficiente;
- errores de conexion, timeout, JSON no valido, error de Ollama o respuesta vacia se convierten en `RuntimeError`.

No existe evaluacion automatica de factualidad, groundedness, utilidad, completitud ni calidad de citas. Tampoco hay comparacion sistematica entre modelos Ollama.

## 6. Pruebas automatizadas

El framework usado es `unittest`, incluido en la biblioteca estandar de Python. Los tests se organizan por archivo `test_*.py` dentro de `tests/`. Usan `tempfile.TemporaryDirectory`, clases falsas como `_FakeOpenAI`, `FakeEmbeddingClient`, `_FakeClient` y factories falsas para evitar llamadas reales a OpenAI, Ollama o modelos BGE en la mayoria de pruebas.

No se mide cobertura con `coverage.py` ni se ha encontrado configuracion de CI. No hay tests end-to-end que procesen corpus real, reconstruyan indices y generen respuestas con Ollama real.

| Tipo de prueba | Componentes cubiertos | Herramienta | Comando real | Resultado esperado | Limitaciones |
| --- | --- | --- | --- | --- | --- |
| Compilacion | `src`, `tests` | `compileall` | `python -m compileall src tests` | Modulos compilables sin errores sintacticos. | No ejecuta comportamiento. |
| Unitarias por descubrimiento | Todos los `tests/test_*.py` | `unittest` | `python -m unittest discover -s tests` | Todos los tests pasan. | Usa datos sinteticos; no mide calidad RAG global. |
| Tests por modulo | Un archivo especifico | `unittest` | `python -m unittest discover -s tests -p test_hybrid_retrieval.py` | Pasa el modulo seleccionado. | Cobertura parcial. |
| Procesador | Extraccion simulada, limpieza simulada, duplicados | `unittest` | Igual que suite general | Artefactos esperados y metadata coherente. | No evalua calidad de OpenAI real. |
| Chunking | Chunker y metadata | `unittest` | Igual que suite general | `chunks.json` valido en casos sinteticos. | No juzga todos los documentos reales. |
| Indexacion | BM25 y embeddings | `unittest` | Igual que suite general | Indices temporales construidos y consultables. | Embeddings con cliente falso. |
| Retrieval | RRF, filtros, reranking, diagnostics | `unittest` | Igual que suite general | Ranking y metricas en casos controlados. | No usa dataset real de corpus. |
| Generacion | Contexto, prompt, formato | `unittest` | Igual que suite general | Prompt y fallback correctos. | Cliente Ollama falso; no evalua respuesta real. |

## 7. Evaluacion de retrieval

La evaluacion de retrieval esta implementada, pero requiere que el usuario aporte un dataset. El codigo no contiene un dataset estable en `data/evaluation/` en el estado inspeccionado.

### 7.1 Preguntas de evaluacion y ground truth

`src/retrieval/hybrid/diagnostics.py` espera una lista JSON. Cada elemento debe contener `query` y puede definir ground truth por:

```json
[
  {
    "id": "Q1",
    "query": "pregunta de evaluacion",
    "expected_chunk_ids": ["doc_x_c0001", "doc_x_c0002"]
  },
  {
    "id": "Q2",
    "query": "otra pregunta",
    "expected_source_file": "documento.pdf"
  }
]
```

`expected_chunk_ids` evalua si algun chunk esperado aparece en el ranking. `expected_source_file` es menos estricto: considera acierto si aparece cualquier resultado de ese documento. El codigo permite multiples chunks correctos si se listan varios IDs.

`preguntas.txt` contiene preguntas manuales sobre SII, pero no incluye IDs esperados ni documentos esperados. Por tanto, sirve para ejecucion batch e inspeccion cualitativa, no para calcular hit@k o MRR de forma automatica.

No se ha verificado si las preguntas son sinteticas, generadas por LLM o redactadas manualmente. Por su formato, deben tratarse como preguntas manuales pendientes de curacion con ground truth.

### 7.2 Metricas implementadas

| Metrica | Formula o definicion | Nivel evaluado | Interpretacion | Limitaciones |
| --- | --- | --- | --- | --- |
| `hit@1` | Proporcion de preguntas cuyo esperado aparece en rango <= 1. | Retrieval. | Acierto en primera posicion. | Depende de ground truth completo. |
| `hit@3` | Proporcion con esperado en rango <= 3. | Retrieval. | Acierto entre los tres primeros. | No mide si hay varios chunks necesarios. |
| `hit@5` | Proporcion con esperado en rango <= 5. | Retrieval. | Cobertura top 5. | No penaliza ruido adicional. |
| `hit@10` | Proporcion con esperado en rango <= 10. | Retrieval. | Cobertura top 10. | Puede ocultar mal ranking si el acierto cae tarde. |
| `MRR` | Media de `1 / rank` del primer esperado; 0 si no aparece. | Retrieval. | Premia que el esperado aparezca alto. | No mide completitud ni diversidad. |
| `failures` | Lista de queries sin esperado recuperado. | Diagnostico. | Facilita revisar fallos. | No explica causa automaticamente. |

No estan implementadas Precision@k, Recall@k, nDCG, MAP, groundedness ni metricas de generacion.

### 7.3 Evaluacion manual de retrieval

La evaluacion manual puede realizarse con `search`, `chat`, `batch` y `compare`. El criterio razonable es revisar si los chunks recuperados:

- responden directamente a la pregunta;
- contienen evidencia parcial pero util;
- pertenecen al documento correcto;
- conservan pagina y seccion;
- no son falsos positivos lexicos;
- no desplazan evidencia mas relevante;
- respetan filtros de documento, version o seguridad.

Esta inspeccion debe registrarse si se quiere usar como evidencia academica. Sin registro de juicios, escala, evaluadores o ground truth, los resultados manuales no pueden presentarse como metrica objetiva.

## 8. Evaluacion de generacion de respuestas

La evaluacion automatica de generacion es limitada. Los tests verifican estructura de prompt, fuentes y fallback, pero no miden exactitud factual.

Mecanismos reales:

| Aspecto | Estado |
| --- | --- |
| Prompt con grounding | Verificado en test con cliente falso. |
| Contexto vacio | Verificado: no llama al modelo. |
| Formato Markdown de fuentes | Verificado. |
| Errores de proveedor | Implementados en cliente, no todos cubiertos por tests especificos. |
| Evaluacion de citas | No implementada. |
| Evaluacion de groundedness | No implementada. |
| Evaluacion humana formal | No documentada como protocolo. |
| Evaluacion por LLM juez | No implementada. |

Metodologicamente, una respuesta puede ser correcta respecto al conocimiento general pero no estar respaldada por los chunks recuperados. Tambien puede estar respaldada parcialmente, pero ser incompleta. El repositorio no contiene mecanismos para distinguir automaticamente estas situaciones.

## 9. Metricas de sistema y operacion

| Metrica operativa | Donde se registra | Fase | Interpretacion | Limitaciones |
| --- | --- | --- | --- | --- |
| Paginas correctas/fallidas | `document_metadata.json`, seccion `extraction` | Extraccion | Estado de extraccion por documento. | No mide fidelidad del texto extraido. |
| Warnings de extraccion/limpieza | `document_metadata.json`, seccion `quality` | Extraccion/limpieza | Incidencias detectadas. | Depende de mecanismos actuales. |
| Numero de chunks | `document_metadata.json` y `chunks.json` | Chunking | Volumen del documento chunked. | No mide calidad semantica. |
| Token counts de chunks | `chunks.json` | Chunking | Tamano aproximado de chunks. | Puede usar aproximacion si no hay `tiktoken`. |
| Chunks indexados/omitidos BM25 | `bm25_stats.json` | BM25 | Cobertura de indexacion lexical. | No mide relevancia. |
| Token counts BM25 | `bm25_stats.json` | BM25 | Distribucion de tokens indexados. | No mide calidad de recuperacion. |
| Tiempo BM25 build | `bm25_stats.json` | BM25 | Duracion de construccion del indice. | Valor local dependiente de hardware/corpus. |
| Chunks indexados/omitidos embeddings | `embedding_index_stats.json` | Embeddings | Cobertura de indexacion vectorial. | No mide calidad semantica. |
| Longitud media de textos de embedding | `embedding_index_stats.json` | Embeddings | Tamano de entrada a embeddings. | No mide relevancia. |
| Tiempo embeddings build | `embedding_index_stats.json` | Embeddings | Duracion de construccion vectorial. | Depende de API, red, hardware y corpus. |
| Tiempos de retrieval | `HybridRetriever.last_diagnostics.timings` | Retrieval | Latencia BM25, embeddings, RRF, reranker y total. | No se persiste automaticamente. |
| Conteos de resultados | `RetrievalDiagnostics` | Retrieval | Resultados por recuperador y fusion. | No mide calidad por si solo. |

No se registra coste de API, consumo de memoria, tasa de fallos historica, latencia de generacion en artefacto persistente ni monitorizacion de produccion.

## 10. Reproducibilidad y trazabilidad experimental

La reproducibilidad depende de fijar corpus, artefactos, modelos y configuracion. El repositorio conserva trazabilidad mediante:

- hashes SHA-256 de PDFs;
- `document_id` derivado de hash;
- `document_metadata.json` con origen, seguridad, extraccion, limpieza y chunking;
- `chunks.json` con `chunk_id`, `source_file`, paginas, secciones y contenidos separados para BM25/embeddings;
- configs de indices (`bm25_config.json`, `embedding_index_config.json`);
- stats de indices;
- variables documentadas en `.env.example`;
- comandos CLI reproducibles.

No se ha encontrado uso de semillas aleatorias para generacion o reranking. Ollama no recibe `seed`. OpenAI embeddings dependen del proveedor externo y de la version del modelo.

### Requisitos para reproducir un resultado

Para comparar resultados de retrieval o generacion deben mantenerse constantes:

- PDFs de entrada y sus hashes;
- version de `document_raw.md`, `document_limpio.md` y `document_metadata.json`;
- estrategia y version de chunking (`chunking_version=1.0`);
- `chunks.json`;
- configuracion BM25 y tokenizador;
- modelo de embeddings y dimensiones;
- contenido de Chroma y BM25 reconstruidos desde los mismos chunks;
- parametros `HYBRID_BM25_TOP_K`, `HYBRID_EMBEDDING_TOP_K`, `HYBRID_FINAL_TOP_K`, `HYBRID_RRF_K`;
- estado de reranking y modelo BGE;
- filtros aplicados;
- modelo Ollama, prompt y limites de contexto;
- versiones de dependencias de `requirements.txt`;
- dataset de evaluacion y ground truth.

Si cambia alguno de estos elementos, las metricas no deben compararse como si pertenecieran al mismo experimento.

## 11. Comparacion de configuraciones y analisis de cambios

El proyecto incluye mecanismos parciales de comparacion:

- `src.retrieval.hybrid.cli compare` muestra BM25, embeddings, RRF sin rerank y RRF con rerank;
- `evaluate_retrieval_modes` calcula metricas separadas para `bm25`, `embeddings`, `hybrid_rrf` y `hybrid_rrf_reranked`;
- las estadisticas de BM25 y embeddings permiten comparar inventario de indices si se conservan los archivos generados.

No existe un sistema formal de diff de chunks, comparacion de versiones de corpus, matriz de experimentos, tracking de runs ni almacenamiento historico de evaluaciones. Por ello, cualquier comparacion debe registrar manualmente corpus, configuracion, fecha, commit o estado del codigo, indices usados y dataset.

## 12. Interpretacion de resultados

Pasar `python -m unittest discover -s tests` significa que los contratos funcionales cubiertos por tests no se han roto. No significa que el sistema tenga alta calidad de retrieval ni que responda correctamente a preguntas reales.

Un `bm25_stats.json` o `embedding_index_stats.json` con todos los chunks indexados indica cobertura operativa de indexacion, no relevancia. Un `elapsed_seconds` bajo indica rendimiento local de construccion en ese entorno, no una garantia de latencia en produccion.

Un resultado de `search` debe interpretarse revisando contenido, documento, seccion, paginas, score y ranking. Un resultado de `batch` sin ground truth es una ayuda para inspeccion humana, no una evaluacion automatica.

Una respuesta generada con fuentes debe tratarse como salida fundamentada por instruccion, no como cita verificada automaticamente. El sistema conserva las fuentes disponibles, pero no comprueba que cada frase este soportada por el chunk citado.

## 13. Decisiones metodologicas y justificacion

| Decision o mecanismo existente | Evidencia en codigo/artefactos | Problema que resuelve | Ventajas | Limitaciones | Impacto en la evaluacion |
| --- | --- | --- | --- | --- | --- |
| Usar `unittest` | `tests/test_*.py` | Automatizar regresiones funcionales. | Sin dependencia adicional. | No mide cobertura ni calidad final. | Base de validacion reproducible. |
| Usar fakes/mocks | `_FakeOpenAI`, `FakeEmbeddingClient`, `_FakeClient`, factories fake | Evitar coste/red/modelos reales en tests. | Tests rapidos y deterministas. | No valida proveedores reales. | Aisla logica propia. |
| Validar por fase | Tests separados por modulo | Localizar origen de errores. | Facilita mantenimiento. | No sustituye E2E. | Mejora diagnostico. |
| Persistir stats de indices | `bm25_stats.json`, `embedding_index_stats.json` | Auditar construccion. | Trazabilidad operativa. | No mide relevancia. | Permite comparar inventario. |
| Evaluar retrieval por expected chunks/source | `diagnostics.py` | Medir si aparece evidencia esperada. | Simple y reproducible. | Requiere ground truth completo. | Base para dataset futuro. |
| Comparar modos de retrieval | `evaluate_retrieval_modes`, CLI `compare` | Ver efecto de BM25, embeddings, RRF y rerank. | Ayuda a diagnosticar fallos. | Sin dataset no produce conclusion cuantitativa. | Apoya ajuste metodico. |
| Preguntas manuales batch | `preguntas.txt`, CLI `batch` | Inspeccionar comportamiento en consultas reales. | Facilita revision humana. | Sin ground truth. | Evaluacion cualitativa pendiente de formalizar. |
| Filtros de seguridad testeados | `tests/test_hybrid_retrieval.py` | Evitar fuga por nivel superior. | Valida comportamiento basico. | No hay control de acceso de usuarios. | Reduce riesgo funcional en retrieval. |
| Generacion con cliente falso | `tests/test_ollama_generation.py` | Validar prompt y formato sin Ollama. | Determinista. | No mide calidad de respuestas reales. | Cubre contrato, no factualidad. |

## 14. Robustez, riesgos y amenazas a la validez

Riesgos detectados en el repositorio:

- no existe dataset estable de evaluacion en `data/evaluation/`;
- `preguntas.txt` no contiene ground truth;
- no hay metricas automaticas de generacion;
- no hay verificacion automatica de citas;
- no hay CI/CD verificado;
- no se mide cobertura de tests;
- algunos artefactos muestran mojibake, segun documentacion previa y observacion de salidas;
- el modelo Ollama por defecto no esta totalmente unificado entre dataclass, loader y `.env.example`;
- los tests usan casos sinteticos y fakes, no corpus real completo.

Riesgos metodologicos generales:

- preguntas demasiado directas pueden sobreestimar el retrieval;
- ground truth incompleto penaliza respuestas validas o premia documentos demasiado amplios;
- evaluar solo top-k puede ocultar ruido o falta de completitud;
- cambios de chunking invalidan indices previos;
- cambios de modelo de embeddings alteran rankings;
- cambios de prompts alteran respuestas aunque retrieval sea identico;
- evaluacion manual sin protocolo no es facilmente reproducible;
- ausencia de consultas negativas impide medir rechazo o contexto insuficiente;
- no hay evaluacion especifica de privacidad, seguridad o prompt injection.

## 15. Limitaciones actuales

Con la evidencia disponible no puede afirmarse:

- una precision, recall, MRR o hit rate real del sistema sobre el corpus completo;
- una mejora cuantitativa por usar RRF o reranking mediante Jina;
- calidad factual de las respuestas generadas;
- reduccion cuantificada de alucinaciones;
- correccion automatica de citas;
- robustez ante documentos adversos;
- rendimiento en produccion;
- coste operativo por consulta;
- cobertura estadistica de todos los tipos documentales.

Estas limitaciones no invalidan el sistema; delimitan lo que aun no esta evaluado. Para un TFG, la prioridad alta seria construir un dataset de evaluacion, registrar resultados reproducibles y anadir evaluacion de generacion fundamentada.

## 16. Propuesta de protocolo de evaluacion futura

| Propuesta | Objetivo | Fase afectada | Datos necesarios | Metrica | Procedimiento | Coste o riesgo | Prioridad | Criterio de exito |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dataset con ground truth | Medir retrieval real. | Retrieval | Preguntas, `expected_chunk_ids`, documentos. | hit@k, MRR, Precision@k futura. | Curar preguntas por tipo documental. | Trabajo manual. | Alta | Dataset versionado y ejecutable con CLI `eval`. |
| Evaluacion por documento y por chunk | Separar acierto amplio y evidencia exacta. | Retrieval | Expected source y expected chunks. | hit@k por nivel. | Ejecutar ambos criterios y comparar. | Ground truth mas complejo. | Alta | Reporte distingue documento correcto y chunk correcto. |
| Evaluacion de generacion humana | Medir utilidad y fidelidad. | Generacion | Respuestas, fuentes, rubrica. | Escala manual. | Dos revisores puntuan groundedness, completitud y claridad. | Subjetividad. | Alta | Rubrica reproducible y discrepancias registradas. |
| Validacion automatica de citas | Detectar citas no sustentadas. | Generacion | Respuesta, chunks citados. | Ratio de citas verificadas. | Comprobar que cada cita referencia fuente existente y revisar afirmacion. | Dificil semantica. | Media | Casos de citas inexistentes fallan automaticamente. |
| Consultas negativas | Medir ausencia de evidencia. | Retrieval/generacion | Preguntas fuera del corpus. | Tasa de respuesta insuficiente correcta. | Ejecutar preguntas sin respuesta esperada. | Definir negativos reales. | Media | El sistema evita respuestas no fundamentadas. |
| Benchmark de latencia | Medir tiempos por fase. | Sistema | Preguntas fijas e indices fijos. | ms por fase. | Registrar diagnostics y generacion. | Variabilidad hardware. | Media | Resultados con entorno documentado. |
| Matriz de configuraciones | Comparar top-k, RRF, rerank. | Retrieval | Dataset y configs. | hit@k, MRR. | Ejecutar `eval` variando parametros. | Muchas combinaciones. | Media | Tabla reproducible sin mezclar corpus. |
| Tests de seguridad de filtros | Aumentar confianza en restricciones. | Retrieval | Chunks con niveles A-D. | Casos pass/fail. | Ampliar tests de filtros y Chroma. | Cobertura parcial. | Alta | Ningun resultado supera `max_security_level`. |
| Pruebas de documentos complejos | Evaluar tablas, anexos, capturas. | Extraccion/chunking | Muestra representativa. | Rubrica manual. | Revisar raw, limpio y chunks. | Tiempo experto. | Media | Incidencias registradas y corregibles. |

## 17. Uso operativo y comandos

Tests y compilacion:

```bash
python -m compileall src tests
python -m unittest discover -s tests
python -m unittest discover -s tests -p test_hybrid_retrieval.py
```

Procesado y chunking para validar artefactos:

```bash
python -m src.cli process-file "PDFs/documento.pdf"
python -m src.cli process-all
python -m src.cli chunk-file "outputs/NombreDocumento"
python -m src.cli chunk-all
python -m src.cli pipeline
```

Indexacion y consulta BM25:

```bash
python -m src.indexing.bm25.cli index-file --input "outputs/NombreDocumento/chunks.json" --output data/indexes/bm25
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
python -m src.indexing.bm25.cli search --index data/indexes/bm25 --query "consulta" --top-k 10
```

Indexacion, consulta y stats de embeddings:

```bash
python -m src.indexing.embeddings.cli index-file --input "outputs/NombreDocumento/chunks.json" --persist-dir data/indexes/chroma --collection rag_chunks_openai
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai
python -m src.indexing.embeddings.cli search --persist-dir data/indexes/chroma --collection rag_chunks_openai --query "consulta" --top-k 10
python -m src.indexing.embeddings.cli stats --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

Retrieval manual:

```bash
python -m src.retrieval.hybrid.cli search --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli compare --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --top-k 5
```

Batch de preguntas manuales:

```bash
python -m src.retrieval.hybrid.cli batch --questions-file preguntas.txt --output retrieval_batch.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Evaluacion cuantitativa de retrieval, si se crea un dataset:

```bash
python -m src.retrieval.hybrid.cli eval --dataset data/evaluation/retrieval_questions.json --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Generacion para inspeccion manual:

```bash
python -m src.retrieval.hybrid.cli answer --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.retrieval.hybrid.cli answer-chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Errores frecuentes:

| Error | Interpretacion |
| --- | --- |
| Falta `OPENAI_API_KEY` | Necesaria para extraccion, limpieza y embeddings reales. |
| `No se encontraron archivos JSON` | La ruta de chunks o outputs no contiene entradas indexables. |
| `No hay chunks validos` | Todos los chunks fueron omitidos o estan vacios. |
| `FileNotFoundError` en indices | BM25 o Chroma no estan construidos en la ruta indicada. |
| Dataset no encontrado en `eval` | Debe crearse el JSON de evaluacion antes de ejecutar metricas. |
| Error de Ollama | El servidor local no esta arrancado o el modelo no esta disponible. |

## 18. Conclusion

El estado actual de validacion es solido a nivel funcional por fases: existen tests para procesado, limpieza auxiliar, metadatos, chunking, BM25, embeddings, retrieval hibrido y generacion con cliente falso. Tambien existen validaciones runtime y artefactos estadisticos de indexacion que permiten auditar compatibilidad y cobertura operativa.

Las conclusiones que pueden sostenerse son: el repositorio dispone de una suite `unittest`; los principales contratos de datos estan cubiertos por casos sinteticos; los indices actuales registran configuracion y estadisticas; y el modulo de diagnostics puede calcular hit@k y MRR cuando se proporciona un dataset con ground truth.

No puede afirmarse todavia una calidad cuantitativa del sistema RAG completo. Falta un dataset de evaluacion versionado, faltan metricas de generacion, falta evaluacion formal de citas y no hay benchmark end-to-end reproducible sobre preguntas reales con respuestas esperadas.

La prioridad metodologica para una memoria de TFG es transformar la validacion funcional existente en un protocolo experimental: definir preguntas, ground truth, corpus congelado, configuraciones comparables, metricas de retrieval, evaluacion manual de respuestas y registro persistente de resultados. Mantener la trazabilidad entre documentos, chunks, indices, resultados de retrieval y respuestas es la condicion necesaria para que cualquier conclusion futura sea auditable.
