# 04. Embeddings y base vectorial

## 1. Introducción

La fase de embeddings e indexación vectorial introduce recuperación semántica sobre los `chunks` generados por el pipeline documental. A diferencia de BM25, que recupera por coincidencia léxica de términos, los embeddings representan cada fragmento textual como un vector numérico dentro de un espacio semántico. Esto permite comparar consultas y chunks aunque no compartan exactamente las mismas palabras.

En un RAG corporativo, esta capacidad es útil cuando el usuario formula preguntas en lenguaje natural, utiliza sinónimos, reformula conceptos o pregunta por una idea que está expresada con otra terminología en el documento. Por ejemplo, una consulta sobre obligaciones, condiciones de servicio o procedimientos internos puede no coincidir literalmente con el texto original, pero sí estar próxima semánticamente a un chunk relevante.

En este proyecto, la recuperación vectorial complementa al índice BM25. BM25 conserva valor para nombres propios, códigos, artículos, referencias exactas, siglas y términos técnicos; los embeddings aportan cobertura conceptual. La arquitectura real mantiene ambos índices separados: BM25 consume `content_for_bm25`, mientras que el índice vectorial consume principalmente `content_for_embedding`. Ambos devuelven resultados con `chunk_id`, contenido y metadatos para que el retrieval híbrido pueda fusionarlos posteriormente mediante RRF.

La implementación actual utiliza embeddings de OpenAI y persistencia local con ChromaDB. La fase no genera respuestas por sí misma: produce y consulta una colección vectorial persistente, cuyos resultados pueden usarse de forma independiente o como entrada al retrieval híbrido, reranking y generación final con Ollama.

## 2. Objetivos funcionales de la fase

Los objetivos funcionales respaldados por el código son:

| Objetivo funcional | Evidencia | Problema que resuelve dentro del RAG |
| ------------------ | --------- | ------------------------------------ |
| Transformar chunks en vectores | `EmbeddingIndexer._build`, `OpenAIEmbeddingClient.embed_texts` | Permite comparar fragmentos por similitud semántica, no solo por términos exactos. |
| Usar un campo textual específico para embeddings | `EmbeddingConfig.field_used = "content_for_embedding"` | Separa la representación semántica de la representación léxica usada por BM25. |
| Persistir vectores y metadatos | `storage.get_collection`, `collection.upsert` | Evita recalcular embeddings en cada consulta y mantiene trazabilidad documental. |
| Recuperar resultados vectoriales | `EmbeddingRetriever.search` | Devuelve chunks candidatos para consultas semánticas. |
| Conservar relación vector-chunk-documento | `chunk_id`, `document_id`, `source_file` | Permite enlazar resultados con documentos originales y con otros índices. |
| Aplicar filtros por metadatos | `_chroma_where`, `_matches_filters` | Permite restringir búsquedas por documento, fuente, seguridad o versión de chunking. |
| Proporcionar candidatos al retrieval híbrido | `HybridRetriever` | Permite fusionar recuperación semántica y léxica. |
| Registrar configuración y estadísticas | `write_index_files`, `_config_payload`, `_stats` | Facilita auditoría, reproducibilidad y diagnóstico de índices generados. |
| Reemplazar una colección cuando se solicita | `--replace`, `reset_collection` | Permite reconstruir intencionadamente el índice vectorial. |

Estos objetivos refuerzan dos propiedades necesarias en el sistema: cobertura semántica y trazabilidad. La primera ayuda a recuperar fragmentos aunque la consulta esté formulada de otra manera; la segunda permite que las respuestas posteriores se apoyen en fuentes identificables.

## 3. Ubicación dentro de la arquitectura global

El flujo real relacionado con embeddings y base vectorial es:

```text
Documento original
    ↓
Extracción y limpieza
    ↓
document_limpio.md + document_metadata.json
    ↓
Chunking
    ↓
chunks.json
    ↓
Selección de content_for_embedding
    ↓
Generación de embeddings con OpenAI
    ↓
Inserción en colección Chroma
    ↓
data/indexes/chroma/
    ├─ chroma.sqlite3
    ├─ embedding_index_config.json
    ├─ embedding_index_stats.json
    └─ ficheros internos de Chroma
    ↓
Consulta semántica
    ↓
Resultados vectoriales candidatos
    ↓
Retrieval híbrido / reranking / generación con Ollama
```

La fase recibe archivos `chunks.json` generados por `src/chunking/`. Produce una colección persistente en ChromaDB y dos archivos JSON auxiliares: `embedding_index_config.json` y `embedding_index_stats.json`. Los resultados son consumidos directamente por `src/indexing/embeddings/cli.py` y por `src/retrieval/hybrid/retriever.py`.

La sincronización entre chunks, vectores y metadatos es crítica. Si cambia `chunk_id`, el retrieval híbrido no puede fusionar correctamente resultados BM25 y vectoriales. Si cambia `content_for_embedding`, el vector almacenado deja de representar el texto actual. Si cambian metadatos usados por filtros, la colección puede devolver resultados inconsistentes respecto a las restricciones solicitadas.

## 4. Fundamento teórico de los embeddings

Un embedding textual es una representación numérica de un texto en forma de vector. La hipótesis práctica es que textos con significado similar se sitúan cerca en el espacio vectorial. En recuperación semántica, tanto la consulta como los documentos se transforman en vectores comparables; después se recuperan los vecinos más próximos de la consulta.

Desde el punto de vista teórico, la proximidad entre vectores puede calcularse mediante similitud coseno, distancia euclídea, producto escalar u otras métricas. En la implementación de este proyecto, Chroma se crea con metadato `{"hnsw:space": "cosine"}`, por lo que la configuración declara espacio coseno para la colección. El recuperador recibe de Chroma valores de `distance` y los transforma en una puntuación interna mediante:

```text
score = 1 / (1 + distance)
```

Esta puntuación no es una probabilidad. Sirve para ordenar resultados de la búsqueda vectorial dentro de una consulta concreta. Un chunk cercano puede estar relacionado con la pregunta, pero no necesariamente responderla de forma completa, actualizada o suficiente. Por ello, los resultados vectoriales se complementan con metadatos, fusión híbrida y, cuando está activado, reranking.

Conceptualmente, BM25 y embeddings cubren necesidades distintas:

| Aspecto | BM25 | Embeddings |
| ------- | ---- | ---------- |
| Base de recuperación | Coincidencia de tokens. | Proximidad vectorial. |
| Fortaleza típica | Códigos, nombres, siglas, referencias exactas. | Paráfrasis, conceptos, lenguaje natural. |
| Debilidad típica | Sinónimos y formulaciones distintas. | Resultados relacionados pero no necesariamente exactos. |
| Papel en el proyecto | Índice léxico local. | Índice semántico OpenAI + Chroma. |
| Integración | Se fusiona por RRF. | Se fusiona por RRF. |

No existe en el repositorio una evaluación cuantitativa que mida una mejora concreta al combinar ambos métodos. La complementariedad se justifica técnicamente por sus mecanismos diferentes, no por métricas experimentales incluidas.

## 5. Organización del código y responsabilidades

El componente vectorial está ubicado en `src/indexing/embeddings/`.

| Componente | Ruta | Responsabilidad | Entradas | Salidas | Dependencias |
| ---------- | ---- | --------------- | -------- | ------- | ------------ |
| Paquete embeddings | `src/indexing/embeddings/__init__.py` | Exporta clases principales. | Módulos internos. | `EmbeddingIndexer`, `EmbeddingRetriever`. | `builder.py`, `retriever.py`. |
| Configuración | `src/indexing/embeddings/config.py` | Define modelo, dimensiones, Chroma, batch y campo indexable. | `.env`, argumentos CLI, valores por defecto. | `EmbeddingConfig`. | `dotenv`, `os`, `Path`. |
| Cliente OpenAI | `src/indexing/embeddings/openai_client.py` | Genera embeddings de textos y queries mediante API OpenAI. | Textos o query. | Listas de floats. | `openai.OpenAI`, `EmbeddingConfig`. |
| Carga de chunks | `src/indexing/embeddings/chunk_loader.py` | Lee `chunks.json`, valida y prepara chunks indexables. | Archivo o directorio de chunks. | `EmbeddingChunk`, metadatos, motivos de descarte. | `json`, `Counter`, `utils.py`. |
| Construcción | `src/indexing/embeddings/builder.py` | Genera embeddings, inserta en Chroma y escribe config/stats. | `EmbeddingChunk`, cliente OpenAI, colección Chroma. | `EmbeddingBuildResult`, colección persistida. | `OpenAIEmbeddingClient`, `storage.py`. |
| Persistencia | `src/indexing/embeddings/storage.py` | Crea/carga/resetea colecciones Chroma y escribe JSON auxiliares. | Ruta persistente, colección, payloads. | Colección Chroma, config y stats. | `chromadb`. |
| Recuperación | `src/indexing/embeddings/retriever.py` | Genera embedding de query, consulta Chroma y formatea resultados. | Query, `top_k`, filtros. | Lista de resultados `retriever="embedding"`. | `EmbeddingConfig`, `OpenAIEmbeddingClient`, Chroma. |
| Esquemas | `src/indexing/embeddings/schemas.py` | Define estructuras internas. | Datos preparados. | `EmbeddingChunk`, `EmbeddingBuildResult`. | `dataclasses`. |
| Utilidades | `src/indexing/embeddings/utils.py` | Serializa metadatos para Chroma y genera banderas de calidad. | Metadatos y textos. | Metadatos compatibles, flags. | `json`. |
| CLI embeddings | `src/indexing/embeddings/cli.py` | Expone indexación, búsqueda y estadísticas por consola. | Argumentos CLI. | Colección, JSON de resultados o stats. | `argparse`, componentes anteriores. |

Los puntos de entrada públicos son `EmbeddingIndexer`, `EmbeddingRetriever`, `load_embedding_config` y la CLI `python -m src.indexing.embeddings.cli`.

## 6. Modelo de datos de entrada

La entrada estándar es `chunks.json`. El loader acepta dos formatos: un objeto con clave raíz `chunks` o una lista directa de chunks. El contrato operativo del pipeline es el primero.

Ejemplo simplificado y anonimizado:

```json
{
  "document_id": "documento_corporativo",
  "source_file": "documento_corporativo.pdf",
  "file_hash_sha256": "hash_anonimizado",
  "security_level": "D",
  "chunking_version": "1.0",
  "chunking_strategy": "semantic_hierarchical_hybrid",
  "chunks": [
    {
      "chunk_id": "documento_corporativo_c0001",
      "document_id": "documento_corporativo",
      "source_file": "documento_corporativo.pdf",
      "file_hash_sha256": "hash_anonimizado",
      "pages": [1],
      "section_path": ["Contrato", "Mantenimiento"],
      "content": "Texto principal del fragmento...",
      "content_for_embedding": "Documento: documento_corporativo.pdf\nSección: Contrato > Mantenimiento\n\nTexto principal del fragmento...",
      "content_for_bm25": "documento_corporativo.pdf Contrato Mantenimiento\n\nTexto principal del fragmento...",
      "security_level": "D",
      "security_level_id": 3,
      "token_count": 140,
      "char_count": 900,
      "should_index": true
    }
  ]
}
```

El campo vectorizado por defecto es `content_for_embedding`, definido en `EmbeddingConfig.field_used`. Si está vacío, `chunk_loader._prepare_chunk` usa `content` como fallback y añade la bandera de calidad `missing_content_for_embedding`.

Los campos preservados como metadatos son:

| Campo | Origen | Uso |
| ----- | ------ | --- |
| `chunk_id` | Chunk | ID de Chroma, trazabilidad y fusión híbrida. |
| `document_id` | Chunk o raíz | Identificación documental y filtros. |
| `source_file` | Chunk o raíz | Fuente visible y filtros. |
| `pages` | Chunk | Contextualización de fuentes. |
| `section_path` | Chunk | Contexto jerárquico. |
| `section_path_text` | Derivado de `section_path` | Representación textual de la jerarquía. |
| `security_level` | Chunk | Metadato informativo de seguridad. |
| `security_level_id` | Chunk, por defecto `3` si falta | Filtros y restricción por nivel máximo en retrieval híbrido. |
| `token_count` | Chunk | Auditoría del tamaño original. |
| `char_count` | Chunk o longitud de `content` | Auditoría del tamaño original. |
| `chunking_version` | Raíz | Compatibilidad entre índices. |
| `file_hash_sha256` | Chunk o raíz | Trazabilidad respecto al documento procesado. |
| `embedding_model` | Configuración | Auditoría del modelo usado. |
| `embedding_dimensions` | Configuración | Compatibilidad dimensional. |
| `quality_flags` | Derivado | Diagnóstico de contenido. |
| `indexed_at` | Construcción del índice | Fecha de inserción en colección. |

Modificar el texto de un chunk después de generar su vector rompe la correspondencia entre vector y contenido. En ese caso debe regenerarse el embedding y actualizarse la colección.

## 7. Modelo de embeddings utilizado

La implementación utiliza OpenAI Embeddings API mediante la librería `openai`.

| Elemento | Implementación verificada |
| -------- | ------------------------- |
| Proveedor | OpenAI. |
| Cliente | `openai.OpenAI` en `OpenAIEmbeddingClient`. |
| Modelo por defecto | `text-embedding-3-large`. |
| Dimensiones por defecto | `3072`. |
| Ejecución | API externa, no inferencia local. |
| Campo vectorizado | `content_for_embedding`, con fallback a `content`. |
| Batch por defecto | `64`. |
| Variable obligatoria | `OPENAI_API_KEY` cuando `require_api_key=True`. |
| Variables leídas por código | `OPENAI_EMBEDDING_MODEL`, `OPENAI_EMBEDDING_DIMENSIONS`, `CHROMA_PERSIST_DIR`, `CHROMA_COLLECTION_NAME`, `EMBEDDING_BATCH_SIZE`. |

`OpenAIEmbeddingClient._embed_batch` llama a:

```python
self.client.embeddings.create(
    model=self.config.embedding_model,
    input=texts,
    dimensions=self.config.embedding_dimensions,
)
```

El código no implementa normalización manual de vectores, truncado explícito por longitud de entrada ni selección dinámica de modelo. Tampoco define límites de tokens del proveedor. La dimensión utilizada se pasa explícitamente a la API y también se almacena en metadatos y configuración.

La sustitución del modelo tendría consecuencias directas: habría que regenerar todos los vectores, revisar dimensiones, mantener el mismo modelo en indexación y consulta, y reconstruir cualquier colección Chroma que haya sido creada con embeddings incompatibles.

### Criterios de adecuación para el dominio documental

Para un RAG corporativo son relevantes la consistencia entre indexación y consulta, la capacidad de representar textos largos de chunks, el coste por llamada a API, la disponibilidad del servicio externo, la privacidad del contenido enviado al proveedor, la estabilidad dimensional y la integración con la base vectorial.

El proyecto verifica integración con OpenAI y Chroma, pero no incluye una evaluación comparativa de modelos, métricas multilingües ni pruebas de calidad semántica por dominio. Por tanto, cualquier afirmación sobre superioridad del modelo queda pendiente de evaluación experimental.

## 8. Generación de embeddings

La generación se realiza en `EmbeddingIndexer._build`.

```text
chunks.json
    ↓
load_chunks_from_file / load_chunks_from_directory
    ↓
Validación y preparación de EmbeddingChunk
    ↓
Selección de embedding_text
    ↓
Generación por batches con OpenAI
    ↓
Construcción de metadatos con indexed_at
    ↓
collection.upsert(ids, embeddings, documents, metadatas)
    ↓
Escritura de embedding_index_config.json y embedding_index_stats.json
```

Pasos implementados:

| Paso | Qué hace | Ventaja | Riesgo o limitación |
| ---- | -------- | ------- | ------------------- |
| Lectura de chunks | Lee JSON con `utf-8-sig`. | Tolera BOM y formato raíz/lista. | Si el esquema no encaja, se descarta o falla. |
| Validación de existencia | `load_chunks_from_file` y directorio lanzan `FileNotFoundError`. | Evita indexar rutas inexistentes. | Requiere rutas correctas. |
| Selección de texto | Usa `content_for_embedding`; fallback a `content`. | Mantiene compatibilidad con chunks incompletos. | El fallback puede perder contexto enriquecido. |
| Filtro `should_index` | Excluye chunks marcados como no indexables. | Respeta decisiones de chunking. | Depende de que el campo esté bien generado. |
| Deduplicación por `chunk_id` | Omite IDs repetidos en la carga. | Evita colisiones en Chroma. | No deduplica contenido textual equivalente. |
| Filtro por longitud | Exige `min_chars`. | Reduce fragmentos poco informativos. | Puede descartar textos breves relevantes. |
| Generación por batches | `OpenAIEmbeddingClient.embed_texts` itera con `batch_size`. | Reduce número de llamadas respecto a texto individual. | Sigue dependiendo de API externa. |
| Reintentos | `_embed_batch` intenta hasta 3 veces con espera exponencial acotada. | Mitiga fallos transitorios. | No distingue tipos de error ni límites de tasa específicos. |
| Inserción en Chroma | `collection.upsert` con IDs, vectores, documentos y metadatos. | Permite actualizar registros por ID. | Sin `--replace`, IDs existentes pueden sobrescribirse, pero no se eliminan documentos ausentes. |
| Estadísticas | Registra conteos y longitudes de texto. | Facilita auditoría básica. | No evalúa calidad semántica. |

Si OpenAI devuelve un número de embeddings distinto al número de textos enviados, el cliente lanza `RuntimeError`. Si no hay chunks válidos, el indexador lanza `ValueError("No hay chunks validos para indexar con embeddings.")`.

## 9. Base vectorial y persistencia

La base vectorial utilizada es ChromaDB mediante `chromadb.PersistentClient`. El despliegue es local y persistente en disco; no se observa conexión a un servidor Chroma externo.

La colección se obtiene con:

```python
client.get_or_create_collection(
    name=collection_name,
    metadata={"hnsw:space": "cosine"}
)
```

| Artefacto o elemento | Ubicación o nombre real | Función | Relación con el pipeline |
| -------------------- | ----------------------- | ------- | ------------------------ |
| Directorio persistente | `data/indexes/chroma` por defecto | Almacena la base vectorial Chroma. | Consumido por búsqueda semántica e híbrida. |
| Colección | `rag_chunks_openai` por defecto | Agrupa vectores de chunks. | Se consulta por `EmbeddingRetriever`. |
| SQLite Chroma | `data/indexes/chroma/chroma.sqlite3` observado | Metadatos internos de Chroma. | Persistencia de la base vectorial. |
| Archivos internos Chroma | Subcarpetas con binarios como `index_metadata.pickle`, `data_level0.bin`, `link_lists.bin` | Estructuras internas generadas por Chroma. | No se manipulan directamente desde el proyecto. |
| Configuración auxiliar | `embedding_index_config.json` | Guarda modelo, dimensiones, colección, campo y fuentes. | Auditoría de compatibilidad. |
| Estadísticas auxiliares | `embedding_index_stats.json` | Guarda conteos, longitudes y tiempo de construcción. | Diagnóstico operativo. |

El uso de una base vectorial evita gestionar manualmente vectores en archivos planos. Chroma proporciona persistencia, consulta por embeddings, almacenamiento de documentos y metadatos, y filtros compatibles con las búsquedas implementadas. El proyecto no manipula directamente la estructura interna del índice Chroma.

Aunque Chroma genera ficheros internos asociados a índices vectoriales, este documento no atribuye características avanzadas como replicación, compresión o configuración detallada de HNSW más allá del metadato `hnsw:space = cosine`, porque no aparecen configuradas explícitamente en el código.

## 10. Consulta semántica y recuperación vectorial

La búsqueda vectorial se implementa en `EmbeddingRetriever.search`.

```text
Query del usuario
    ↓
OpenAIEmbeddingClient.embed_query
    ↓
collection.query(query_embeddings=[...])
    ↓
Recuperación de documents, metadatas y distances
    ↓
Conversión distance → score
    ↓
Filtrado final por metadatos
    ↓
Ordenación y rank
    ↓
Resultados retriever="embedding"
```

La query se vectoriza con el mismo `EmbeddingConfig` que usa el recuperador. Para mantener coherencia, el modelo y dimensiones deben coincidir con los usados en la indexación de la colección.

La consulta a Chroma solicita:

```python
include=["documents", "metadatas", "distances"]
n_results=max(top_k * 3, top_k)
```

El multiplicador `top_k * 3` permite recuperar más candidatos de Chroma antes de aplicar el filtrado final en Python. Después, `_format_results` transforma cada distancia en `score = 1/(1+distance)`, ordena por score descendente y asigna `rank`.

Ejemplo simplificado de resultado:

```json
{
  "chunk_id": "documento_corporativo_c0001",
  "document_id": "documento_corporativo",
  "source_file": "documento_corporativo.pdf",
  "content": "Texto principal del fragmento recuperado...",
  "score": 0.8,
  "rank": 1,
  "retriever": "embedding",
  "metadata": {
    "pages": [1],
    "section_path": ["Contrato", "Mantenimiento"],
    "security_level": "D",
    "security_level_id": 3,
    "chunking_version": "1.0",
    "embedding_model": "text-embedding-3-large",
    "embedding_dimensions": 3072,
    "quality_flags": []
  }
}
```

El código no valida explícitamente queries vacías en `EmbeddingRetriever.search`; si se invoca directamente, la query se envía al cliente de embeddings. En el flujo híbrido sí se valida que la query no esté vacía.

### Interpretación de la similitud semántica

Que un chunk aparezca próximo a una consulta significa que su vector está cerca del vector de la query según la métrica configurada en la colección. Esa proximidad puede indicar relación conceptual, pero no garantiza que el fragmento responda por completo a la pregunta.

Los resultados semánticos pueden ser menos precisos que una coincidencia exacta cuando la pregunta contiene códigos, artículos, versiones o nombres específicos. Por ello, la arquitectura combina embeddings con BM25 y puede aplicar reranking. El tamaño del chunk también influye: chunks demasiado amplios pueden mezclar temas y generar vectores menos específicos; chunks demasiado cortos pueden carecer de contexto semántico suficiente.

## 11. Metadatos, filtros y trazabilidad

Los metadatos se preparan en `chunk_loader._prepare_chunk` y se adaptan a Chroma mediante `to_chroma_metadata`. Como Chroma requiere valores escalares en metadatos, listas como `pages`, `section_path` y `quality_flags` se serializan como JSON en string. Al recuperar resultados, `parse_json_field` reconstruye listas para el formato de salida.

| Campo | Generación | Consumo | Impacto si se pierde |
| ----- | ---------- | ------- | -------------------- |
| `chunk_id` | Chunk original | Chroma ID, RRF, trazabilidad | No se puede fusionar ni citar el chunk de forma estable. |
| `document_id` | Chunk o raíz | Filtros, resultados, híbrido | Se pierde agrupación por documento. |
| `source_file` | Chunk o raíz | Filtros y presentación de fuentes | Se dificulta identificar el documento original. |
| `pages` | Chunk | Generación de contexto y fuentes | Se pierde referencia a páginas. |
| `section_path` | Chunk | Contexto, generación y presentación | Se pierde jerarquía documental. |
| `section_path_text` | Derivado | Disponible en Chroma | Facilita inspección textual, aunque no se devuelve en el resultado final. |
| `security_level` | Chunk | Resultado final | Se pierde clasificación informativa. |
| `security_level_id` | Chunk o valor por defecto | Filtros y nivel máximo en híbrido | Puede fallar restricción por seguridad. |
| `token_count` | Chunk | Metadato persistido | Se pierde auditoría de tamaño. |
| `char_count` | Chunk o contenido | Metadato persistido | Se pierde auditoría de tamaño. |
| `chunking_version` | Raíz | Filtros y compatibilidad | Se mezcla contenido de versiones distintas. |
| `file_hash_sha256` | Chunk o raíz | Trazabilidad | Se pierde relación con versión del documento. |
| `embedding_model` | Configuración | Resultado y auditoría | No se puede verificar compatibilidad de modelo. |
| `embedding_dimensions` | Configuración | Resultado y auditoría | No se puede verificar compatibilidad dimensional. |
| `quality_flags` | `quality_flags` | Resultado final | Se pierden señales diagnósticas. |
| `indexed_at` | Construcción | Metadato Chroma | Se pierde referencia temporal de indexación. |

### Filtros por metadatos

La búsqueda vectorial convierte filtros en cláusulas Chroma solo para estas claves:

```text
document_id
source_file
security_level_id
chunking_version
```

Si el valor es lista, tupla o conjunto, se usa `$in`; si es escalar, se usa igualdad. Después de la consulta, `_matches_filters` aplica un segundo filtrado en Python.

No existe control de acceso completo en el recuperador vectorial aislado. El campo `security_level_id` permite filtrar, pero la política de permisos depende de la capa que invoque el retriever. En `HybridRetriever`, `max_security_level` se transforma en una lista de niveles permitidos mediante `add_security_pre_filter` y se refuerza con `apply_post_filters`.

## 12. Parámetros y configuración

| Parámetro | Ubicación en código o configuración | Valor por defecto | Función | Riesgo si aumenta | Riesgo si disminuye |
| --------- | ----------------------------------- | ----------------: | ------- | ----------------- | ------------------- |
| `OPENAI_API_KEY` | `.env`, `load_embedding_config` | Sin valor | Autenticación OpenAI. | No aplica como magnitud. | Si falta, falla cuando se requiere API key. |
| `embedding_model` / `OPENAI_EMBEDDING_MODEL` | `EmbeddingConfig`, env | `text-embedding-3-large` | Modelo de embeddings. | Cambiarlo obliga a reindexar. | Cambiarlo obliga a reindexar. |
| `embedding_dimensions` / `OPENAI_EMBEDDING_DIMENSIONS` | `EmbeddingConfig`, env, CLI | `3072` | Dimensión solicitada a OpenAI. | Más almacenamiento y posible coste de cálculo. | Menor representación, requiere colección compatible. |
| `persist_dir` / `CHROMA_PERSIST_DIR` | `EmbeddingConfig`, env, CLI | `data/indexes/chroma` | Ruta de persistencia Chroma. | No aplica como magnitud. | No aplica como magnitud. |
| `collection_name` / `CHROMA_COLLECTION_NAME` | `EmbeddingConfig`, env, CLI | `rag_chunks_openai` | Nombre de colección. | No aplica como magnitud. | No aplica como magnitud. |
| `batch_size` / `EMBEDDING_BATCH_SIZE` | `EmbeddingConfig`, env, CLI | `64` | Tamaño de lote enviado a OpenAI. | Puede aumentar riesgo de errores por límites externos. | Más llamadas y mayor overhead. |
| `field_used` | `EmbeddingConfig.field_used` | `content_for_embedding` | Campo textual vectorizado. | No aplica como magnitud. | No aplica como magnitud. |
| `min_chars` | `EmbeddingConfig.min_chars` | `20` | Longitud mínima del texto vectorizable. | Excluye más chunks breves. | Incluye más fragmentos potencialmente ruidosos. |
| `index_version` | `EmbeddingConfig.index_version` | `openai_chroma_v1` | Identificación de versión. | No aplica como magnitud. | No aplica como magnitud. |
| `top_k` | CLI `search`, `EmbeddingRetriever.search` | `10` | Resultados finales devueltos. | Más cobertura y coste de revisión/fusión. | Menor cobertura. |
| `n_results` interno | `EmbeddingRetriever.search` | `max(top_k * 3, top_k)` | Candidatos solicitados a Chroma antes de filtrado. | Más coste de consulta. | Puede dejar pocos resultados tras filtros. |
| `hnsw:space` | `storage.get_collection` | `cosine` | Espacio de distancia de Chroma. | No aplica como magnitud. | No aplica como magnitud. |
| `--replace` | CLI embeddings | `False` | Elimina y recrea la colección. | Riesgo de borrar colección si se usa indebidamente. | Si no se usa, pueden quedar registros antiguos. |
| `HYBRID_EMBEDDING_TOP_K` | `src/retrieval/hybrid/config.py` | `40` | Candidatos vectoriales para fusión híbrida. | Más coste y más candidatos. | Menor cobertura semántica. |

La calidad y reproducibilidad dependen de mantener el mismo modelo, dimensiones y campo textual entre indexación y consulta. El coste y la latencia dependen especialmente de OpenAI, del tamaño de lote y del número de chunks indexados o consultados.

## 13. Reindexación, sincronización y compatibilidad de artefactos

La colección vectorial debe mantenerse sincronizada con `chunks.json`. `collection.upsert` actualiza registros con el mismo ID, pero no elimina automáticamente de la colección los chunks que hayan desaparecido del corpus si se indexa sin `--replace`. Por ello, cuando se reconstruye el corpus completo conviene usar `--replace` de forma intencionada.

### Requisitos de regeneración

| Cambio | Acción necesaria | Motivo |
| ------ | ---------------- | ------ |
| Documento original cambia | Reprocesar, chunkear y reindexar | Cambia la fuente textual. |
| `document_limpio.md` cambia | Regenerar chunks y vectores | Cambia `content_for_embedding`. |
| Estrategia de chunking cambia | Regenerar vectores y BM25 | Cambian IDs, límites y metadatos. |
| `content_for_embedding` cambia | Reindexar vectores | El embedding anterior ya no representa el texto. |
| `chunk_id` cambia | Reconstruir colección y BM25 | Afecta a upsert, trazabilidad y RRF. |
| Modelo de embeddings cambia | Reconstruir colección | Mezclar modelos rompe la coherencia del espacio vectorial. |
| Dimensiones cambian | Reconstruir colección | Los vectores deben tener dimensión compatible. |
| Metadatos de filtros cambian | Reindexar o actualizar colección | Los filtros operarían sobre valores obsoletos. |
| Ruta de persistencia cambia | Crear/cargar otra colección | Cambia el artefacto consultado. |
| Solo cambia documentación | No requiere reindexación | No afecta al corpus. |

Desde el fundamento técnico, no deben mezclarse vectores generados por modelos distintos o dimensiones distintas en una misma colección lógica. Aunque Chroma pueda almacenar datos, la comparación de distancias dejaría de tener una interpretación coherente.

## 14. Integración con BM25 y retrieval híbrido

La integración está implementada en `src/retrieval/hybrid/`. `HybridRetriever` carga un `BM25Retriever` y un `EmbeddingRetriever`. Para cada query:

```text
Query
    ↓
BM25 search                  Embedding search
    ↓                              ↓
Resultados léxicos          Resultados semánticos
    └──────────────┬───────────────┘
                   ↓
        Reciprocal Rank Fusion
                   ↓
        Filtros posteriores
                   ↓
        Reranking BGE opcional
                   ↓
        Chunks finales
```

La fusión se realiza mediante `fuse_rankings`, que agrupa por `chunk_id` y calcula contribuciones RRF a partir del ranking de cada recuperador. No se suman directamente las puntuaciones BM25 y vectoriales. Los resultados fusionados incluyen el campo `fusion`, con información de recuperadores coincidentes, ranks y scores originales.

Los filtros se aplican antes de la búsqueda mediante `pre_filters` y `add_security_pre_filter`, y después de la fusión mediante `apply_post_filters`. El reranking mediante Jina API es posterior a RRF y no forma parte de la indexación vectorial.

La generación con Ollama consume los chunks finales del retrieval, no la colección vectorial directamente. `build_evidence_context` construye bloques con `chunk_id`, documento, páginas, sección y contenido, y el generador responde usando ese contexto.

Funcionalidades implementadas:

| Funcionalidad | Estado |
| ------------- | ------ |
| Búsqueda vectorial independiente | Implementada. |
| Búsqueda BM25 independiente | Implementada. |
| Fusión BM25 + embeddings por RRF | Implementada. |
| Reranking remoto mediante Jina API | Implementado en retrieval híbrido. |
| Generación con Ollama sobre resultados recuperados | Implementada. |
| Normalización directa de scores BM25/vectoriales | No implementada. |
| Actualización incremental selectiva documentada | No implementada. |

## 15. Decisiones técnicas y justificación

| Decisión implementada | Evidencia en código | Problema que resuelve | Ventajas | Limitaciones o riesgos | Impacto sobre el RAG |
| --------------------- | ------------------- | --------------------- | -------- | ---------------------- | -------------------- |
| Usar embeddings OpenAI | `OpenAIEmbeddingClient` | Necesidad de representación semántica. | Integra generación vectorial mediante API establecida. | Dependencia externa, coste y privacidad. | Aporta candidatos por significado. |
| Modelo por defecto `text-embedding-3-large` | `EmbeddingConfig.embedding_model` | Fijar configuración reproducible. | Modelo explícito y configurable. | Sin evaluación comparativa local. | Determina espacio vectorial. |
| Dimensión por defecto 3072 | `EmbeddingConfig.embedding_dimensions` | Controlar dimensión generada. | Persistencia auditable. | Más almacenamiento que dimensiones menores. | Debe coincidir entre indexación y query. |
| ChromaDB persistente local | `chromadb.PersistentClient` | Almacenar vectores y metadatos consultables. | Persistencia local y filtros. | Dependencia de formato interno Chroma. | Hace viable recuperación vectorial reutilizable. |
| Colección con espacio coseno | `metadata={"hnsw:space": "cosine"}` | Configurar distancia vectorial. | Adecuada para comparación angular de embeddings. | No se parametriza desde CLI. | Define interpretación de `distance`. |
| Vectorizar `content_for_embedding` | `EmbeddingConfig.field_used` | Separar texto semántico de BM25. | Incluye contexto de documento y sección. | Si se genera mal, el vector representa ruido. | Afecta directamente a recall semántico. |
| Fallback a `content` | `chunk_loader._prepare_chunk` | Evitar descartar chunks por ausencia del campo especializado. | Mayor tolerancia. | Menor enriquecimiento contextual. | Mantiene cobertura con warning. |
| Deduplicar por `chunk_id` | `seen_ids` en loader | Evitar IDs duplicados en upsert. | Previene colisiones. | No detecta duplicados textuales. | Mantiene estabilidad de trazabilidad. |
| Usar `upsert` | `collection.upsert` | Actualizar o insertar registros por ID. | Permite reindexar chunks existentes. | Sin `--replace`, pueden quedar IDs obsoletos. | Requiere política clara de regeneración. |
| Escribir config y stats | `write_index_files` | Auditar el índice construido. | Facilita revisión y documentación. | No valida automáticamente compatibilidad al buscar. | Ayuda a reproducibilidad. |
| Filtros por metadatos | `_chroma_where`, `_matches_filters` | Acotar búsquedas. | Reduce resultados fuera de alcance. | Solo claves permitidas en pre-filtro. | Mejora control operativo. |
| Integración por RRF | `HybridRetriever`, `fuse_rankings` | Combinar rankings heterogéneos. | Evita comparar scores incompatibles. | Depende de buenos candidatos iniciales. | Une recuperación léxica y semántica. |

## 16. Robustez, errores y casos límite

| Mecanismo | Evidencia | Fallo que previene |
| --------- | --------- | ------------------ |
| API key requerida | `load_embedding_config(require_api_key=True)` | Evita llamadas OpenAI sin credenciales. |
| Lectura `utf-8-sig` | `_read_chunks_json` | Tolera BOM en JSON. |
| Validación de ruta | `FileNotFoundError` en loaders | Evita indexar entradas inexistentes. |
| Validación de esquema | `_read_chunks_json` | Evita interpretar JSON incompatible. |
| Omisión de JSON inválidos en directorio | `load_chunks_from_directory` con warning | Permite seguir con otros archivos. |
| Descarte de chunks sin ID | `missing_chunk_id` | Evita registros sin trazabilidad. |
| Deduplicación de IDs | `duplicate_chunk_id` | Evita colisiones de Chroma ID. |
| Descarte de texto vacío | `empty_embedding_text` | Evita embeddings sin contenido. |
| Longitud mínima | `below_min_chars` | Reduce fragmentos poco útiles. |
| Reintentos OpenAI | Tres intentos en `_embed_batch` | Mitiga fallos transitorios. |
| Validación de cantidad de embeddings | `embed_texts` compara longitudes | Evita insertar vectores desalineados. |
| Reset de colección | `--replace`, `reset_collection` | Permite reconstrucción limpia. |
| Stats obligatorias para `stats` | `read_stats` lanza `FileNotFoundError` | Evita mostrar estadísticas inexistentes. |
| Validación de query vacía en híbrido | `HybridRetriever.search` | Evita búsquedas híbridas sin contenido. |
| Validaciones de top-k/rerank/RRF | `_validate_config` | Evita configuraciones incoherentes. |

Las banderas de calidad generadas para embeddings son `has_ilegible`, `has_placeholders`, `very_short_chunk`, `empty_embedding_text` y `missing_content_for_embedding`.

### Limitaciones actuales

| Limitación | Justificación | Consecuencia |
| ---------- | ------------- | ------------ |
| Dependencia de OpenAI | Cliente usa `openai.OpenAI`. | Requiere red, API key y envío de texto a proveedor externo. |
| Coste y latencia externos | Se generan embeddings vía API. | Indexación y consulta dependen del servicio. |
| Sin truncado explícito | No se observa control de longitud de entrada antes de OpenAI. | Textos excesivos dependerían de límites del proveedor. |
| Sin actualización incremental selectiva | Existe `upsert`, pero no detección de documentos eliminados o modificados. | Puede requerirse `--replace` para reconstrucción limpia. |
| Sin caché de embeddings | No hay almacenamiento intermedio por hash de texto. | Reindexar vuelve a llamar a la API. |
| Sin evaluación semántica automatizada específica | Tests verifican formato y flujo, no calidad de recuperación. | No se pueden afirmar métricas de precisión o recall. |
| Filtros limitados | `_chroma_where` admite cuatro claves. | Otros metadatos no se filtran en Chroma directamente. |
| Control de acceso no autónomo | Se filtra por metadatos, no por permisos de usuario. | La política real depende del retrieval híbrido o capa superior. |
| Compatibilidad no validada automáticamente | Config/stats se escriben, pero el retriever no verifica modelo/dimensión contra colección antes de buscar. | Riesgo de consultar colecciones desalineadas. |

### Aspectos pendientes de confirmar

| Aspecto pendiente de confirmar | Motivo |
| ------------------------------ | ------ |
| Límites efectivos de entrada del modelo | El código no fija ni comprueba límite de tokens para embeddings. |
| Política definitiva de privacidad para contenido enviado a OpenAI | La arquitectura usa API externa, pero el código no documenta política organizativa. |
| Criterios cuantitativos de calidad semántica | No hay benchmark de modelos ni métricas validadas en el repositorio. |
| Estrategia futura de versionado/migración de colecciones | Se guarda `index_version`, pero no hay migración automática. |
| Eliminación de registros obsoletos sin `--replace` | `upsert` actualiza/inserta, pero no implementa limpieza selectiva. |

## 17. Uso operativo y ejemplos de ejecución

### Requisitos previos

Instalar dependencias:

```bash
pip install -r requirements.txt
```

Configurar al menos:

```bash
OPENAI_API_KEY=tu_api_key
```

El código también lee, si existen:

```bash
OPENAI_EMBEDDING_MODEL=text-embedding-3-large
OPENAI_EMBEDDING_DIMENSIONS=3072
CHROMA_PERSIST_DIR=data/indexes/chroma
CHROMA_COLLECTION_NAME=rag_chunks_openai
EMBEDDING_BATCH_SIZE=64
```

### Indexar un documento

```bash
python -m src.indexing.embeddings.cli index-file --input "outputs/NombreDocumento/chunks.json" --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

Con reconstrucción de la colección:

```bash
python -m src.indexing.embeddings.cli index-file --input "outputs/NombreDocumento/chunks.json" --persist-dir data/indexes/chroma --collection rag_chunks_openai --replace
```

### Indexar todos los documentos

```bash
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

Reconstrucción completa:

```bash
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai --replace
```

### Buscar en la colección vectorial

```bash
python -m src.indexing.embeddings.cli search --persist-dir data/indexes/chroma --collection rag_chunks_openai --query "que derechos tiene el cliente por el contrato de mantenimiento" --top-k 10
```

### Consultar estadísticas

```bash
python -m src.indexing.embeddings.cli stats --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

El comando `stats` no requiere API key porque llama a `load_embedding_config(require_api_key=False)` y lee `embedding_index_stats.json`.

### Pipeline general

En `src/cli.py`, embeddings solo se construye si se pasa `--build-embeddings` y no se pasa `--skip-embeddings`:

```bash
python -m src.cli pipeline --build-embeddings
python -m src.cli pipeline --build-embeddings --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
python -m src.cli pipeline --build-embeddings --embedding-model text-embedding-3-large --embedding-dimensions 3072 --embedding-batch-size 64
python -m src.cli pipeline --build-embeddings --skip-embeddings
```

### Retrieval híbrido

```bash
python -m src.retrieval.hybrid.cli search --query "¿Cómo se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --bm25-top-k 40 --embedding-top-k 40 --final-top-k 10
```

### Generación con Ollama sobre retrieval híbrido

```bash
python -m src.retrieval.hybrid.cli answer --query "¿Cómo se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --ollama-model llama3.1:8b
```

Errores frecuentes:

| Error | Interpretación |
| ----- | -------------- |
| `Falta OPENAI_API_KEY` | No hay credencial para generar embeddings o vectorizar query. |
| `No hay chunks validos para indexar con embeddings` | Todos los chunks fueron descartados o no había entrada válida. |
| `FileNotFoundError` en `read_stats` | No existe `embedding_index_stats.json` en la ruta indicada. |
| Error de OpenAI tras 3 intentos | Fallo persistente de API, credenciales, red o límites externos. |

## 18. Relación con la calidad final del sistema RAG

La fase vectorial afecta a la calidad final porque determina qué candidatos semánticos se ofrecen al retrieval híbrido. Su aportación principal es recuperar chunks relacionados con la intención de la pregunta aunque no haya coincidencia exacta de términos.

Factores de impacto:

| Factor | Efecto sobre el sistema |
| ------ | ----------------------- |
| `content_for_embedding` | Define la información semántica representada en el vector. |
| Calidad del chunking | Determina si el vector representa una idea coherente o una mezcla de temas. |
| Modelo y dimensiones | Definen el espacio vectorial y compatibilidad entre índice y query. |
| Metadatos | Permiten filtros, trazabilidad y citas posteriores. |
| `embedding_top_k` | Controla cobertura semántica antes de RRF. |
| Reranking | Puede reordenar candidatos fusionados según relevancia posterior. |
| Presupuesto de contexto Ollama | Limita cuántos chunks recuperados llegan a la respuesta. |

Los embeddings pueden mejorar la cobertura conceptual del sistema, pero también pueden recuperar contenido solo tangencialmente relacionado. Por ello, los resultados necesitan filtros, fusión con BM25, posible reranking y generación con citas a fuentes. No existen métricas experimentales en el repositorio que permitan cuantificar mejora de precisión, recall o calidad final.

## 19. Recomendaciones de evolución futura

| Recomendación | Problema que resuelve | Módulo afectado | Beneficio esperado | Riesgo o coste | Prioridad | Criterio de validación |
| ------------- | --------------------- | --------------- | ------------------ | -------------- | --------- | ---------------------- |
| Evaluación automática de retrieval semántico | Falta de métricas específicas. | `tests/`, `data/evaluation/`, `src/indexing/embeddings/` | Medir cobertura y errores por consulta. | Requiere dataset con ground truth. | Alta | Métricas reproducibles por versión de colección. |
| Validación de compatibilidad de colección | Riesgo de consultar con modelo/dimensión distintos. | `retriever.py`, `storage.py` | Fallos más claros antes de buscar. | Añade lectura y comparación de config. | Alta | Error accionable si modelo o dimensión no coinciden. |
| Reindexación selectiva por hash | Reindexación completa innecesaria. | `builder.py`, `chunk_loader.py` | Reducir coste de API. | Mayor complejidad de sincronización. | Media | Prueba que reindexe solo chunks modificados. |
| Caché de embeddings por texto/hash | Repetición de llamadas OpenAI. | `openai_client.py`, almacenamiento auxiliar | Menor coste en reconstrucciones. | Gestión de invalidación. | Media | Misma salida sin llamada externa para textos ya cacheados. |
| Política explícita de limpieza de obsoletos | `upsert` no elimina chunks desaparecidos. | `builder.py`, Chroma | Colecciones más coherentes. | Riesgo de borrar datos si la detección falla. | Alta | Test de eliminación controlada de un chunk ausente. |
| Control de longitud antes de OpenAI | No hay validación de límite de entrada. | `chunk_loader.py`, `openai_client.py` | Errores más previsibles. | Requiere decidir truncado o rechazo. | Media | Tests con chunks largos y mensaje claro. |
| Comparativa de modelos de embeddings | Modelo elegido sin benchmark local. | Evaluación y configuración | Selección basada en evidencia. | Coste de indexar varias colecciones. | Media | Informe con métricas por modelo sobre dataset común. |
| Ampliar filtros vectoriales | Solo cuatro claves en `_chroma_where`. | `retriever.py`, `filters.py` | Búsquedas más específicas. | Riesgo de filtros inconsistentes. | Baja | Tests por cada filtro nuevo. |
| Monitorización de coste y latencia | Dependencia de API externa. | `openai_client.py`, stats | Mejor control operativo. | Añade métricas y logging. | Media | Stats con tiempo por batch y número de textos. |

## 20. Conclusión

La fase de embeddings y base vectorial proporciona al proyecto una vía de recuperación semántica complementaria a BM25. La implementación verificada utiliza OpenAI para generar embeddings, ChromaDB como base vectorial persistente local y `content_for_embedding` como representación textual principal de cada chunk.

Las decisiones más relevantes son mantener separado el índice vectorial del índice BM25, persistir metadatos junto a los vectores, usar `chunk_id` como identificador estable, configurar Chroma con espacio coseno, registrar configuración y estadísticas, y fusionar resultados con BM25 mediante RRF en el retrieval híbrido.

La fase resuelve la limitación de depender exclusivamente de coincidencias exactas, pero introduce riesgos propios: dependencia de API externa, coste, necesidad de reindexación ante cambios, posible recuperación de contenido solo relacionado y ausencia de evaluación cuantitativa específica en el repositorio.

Para mantener la compatibilidad del sistema, deben permanecer alineados `chunks.json`, `content_for_embedding`, `chunk_id`, modelo de embeddings, dimensiones, metadatos de filtros, colección Chroma, BM25 y retrieval híbrido. Cualquier cambio en estos contratos requiere revisar o regenerar los artefactos afectados antes de confiar en los resultados recuperados.
