# 03. Indexación BM25 y recuperación léxica

## 1. Introducción

La indexación BM25 es la fase del sistema RAG encargada de construir un índice léxico sobre los `chunks` generados en la etapa anterior. En este proyecto, BM25 no trabaja sobre PDFs, documentos Markdown completos ni texto extraído sin estructurar, sino sobre el contrato estable `chunks.json`, producido por el módulo de chunking y consumido posteriormente por recuperación híbrida.

Desde el punto de vista de recuperación de información, BM25 permite localizar fragmentos mediante coincidencia de términos. Esto resulta especialmente relevante en un entorno corporativo, donde las consultas pueden contener nombres de productos, referencias contractuales, códigos internos, versiones, módulos, siglas, importes, fechas o denominaciones exactas. En estos casos, una coincidencia léxica bien conservada puede ser más fiable que una representación puramente semántica.

Dentro de la arquitectura real del repositorio, BM25 complementa la indexación vectorial con embeddings. El índice léxico aporta candidatos basados en términos explícitos; el índice vectorial aporta candidatos por similitud semántica. La fase de retrieval híbrido combina ambos rankings mediante Reciprocal Rank Fusion, siempre que estén disponibles los índices BM25 y Chroma configurados.

El papel de BM25 en este proyecto no es generar respuestas, sino recuperar `chunks` candidatos con su contenido, puntuación y metadatos. Esos resultados pueden utilizarse de forma aislada desde la CLI BM25 o como una de las fuentes del retrieval híbrido que alimenta etapas posteriores, incluido el módulo de generación con Ollama cuando se usa el flujo de respuesta implementado.

## 2. Objetivos funcionales de la fase

La implementación BM25 cumple los siguientes objetivos verificables en el código:

| Objetivo funcional | Evidencia | Problema que resuelve dentro del RAG |
| ------------------ | --------- | ------------------------------------ |
| Indexar texto procedente de chunks | `src/indexing/bm25/builder.py`, `BM25Indexer._chunk_to_indexed` | Evita recuperar documentos completos y permite trabajar con unidades adaptadas al contexto del LLM. |
| Usar un campo textual optimizado para BM25 | `BM25Config.field_used = "content_for_bm25"` | Permite indexar una representación textual distinta de la usada por embeddings. |
| Preservar la relación con el chunk original | `IndexedChunk.chunk_id`, `document_id`, `source_file` | Mantiene trazabilidad entre resultado, fragmento recuperado y documento fuente. |
| Mantener metadatos relevantes | `pages`, `section_path`, `security_level`, `security_level_id`, `chunking_version` | Facilita contextualización, filtrado y presentación de fuentes. |
| Persistir el índice localmente | `src/indexing/bm25/storage.py` | Permite reutilizar el índice sin reconstruirlo en cada búsqueda. |
| Consultar el índice desde CLI o desde retrieval híbrido | `src/indexing/bm25/cli.py`, `src/retrieval/hybrid/retriever.py` | Hace posible usar BM25 como buscador independiente o como proveedor de candidatos. |
| Aplicar filtros simples por metadatos | `BM25Retriever._matches_filters` | Permite restringir resultados por campos del chunk o sus metadatos cuando el llamador lo solicita. |
| Descartar chunks no indexables | `min_chars`, `min_tokens`, `should_index` | Evita introducir fragmentos vacíos, demasiado cortos o marcados como no indexables. |

Estos objetivos están orientados a reducir ruido en la recuperación, conservar trazabilidad documental y proporcionar candidatos léxicos compatibles con fases posteriores.

## 3. Ubicación dentro de la arquitectura global

El flujo real relacionado con BM25 puede representarse así:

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
Construcción del índice BM25
    ↓
data/indexes/bm25/
    ├─ bm25_index.pkl
    ├─ bm25_chunks.json
    ├─ bm25_config.json
    └─ bm25_stats.json
    ↓
Consulta léxica BM25
    ↓
Resultados candidatos
    ↓
Retrieval híbrido / reranking / generación con LLM
```

BM25 recibe como entrada archivos `chunks.json`. Cada archivo puede tener una estructura raíz con una clave `chunks` o, por compatibilidad de carga, puede consistir directamente en una lista de chunks. La salida principal del proceso de indexación es un directorio persistente con el índice serializado, los chunks indexados, la configuración utilizada y estadísticas de construcción.

Los resultados BM25 son consumidos directamente por `src/indexing/bm25/cli.py` en búsquedas léxicas, y por `src/retrieval/hybrid/retriever.py` cuando se ejecuta recuperación híbrida. En este segundo caso, las puntuaciones BM25 no se suman directamente con las puntuaciones vectoriales; se usan los rankings de cada recuperador y se fusionan mediante RRF.

El contrato crítico es el formato de `chunks.json`. Si cambian campos como `chunk_id`, `content_for_bm25`, `content`, `document_id`, `source_file` o los metadatos usados por filtros, deben revisarse BM25, embeddings y retrieval híbrido. Si cambia el contenido textual o la tokenización, el índice BM25 debe reconstruirse para mantener coherencia.

## 4. Fundamento teórico de BM25

BM25 es un algoritmo clásico de recuperación de información basado en coincidencia léxica. Dada una consulta, asigna una puntuación a cada documento del corpus según la presencia de los términos de la consulta, su frecuencia dentro del documento y su rareza relativa en el conjunto de documentos indexados.

La formulación estándar de BM25 puede expresarse como:

```text
BM25(D, Q) = Σ IDF(qᵢ) · ((f(qᵢ, D) · (k1 + 1)) /
              (f(qᵢ, D) + k1 · (1 - b + b · |D| / avgdl)))
```

Donde:

| Elemento | Significado |
| -------- | ----------- |
| `D` | Documento o unidad indexada. En este proyecto, equivale a un chunk indexado. |
| `Q` | Consulta del usuario tras tokenización. |
| `qᵢ` | Término individual de la consulta. |
| `f(qᵢ, D)` | Frecuencia del término `qᵢ` dentro del chunk. |
| `IDF(qᵢ)` | Frecuencia inversa de documento: aumenta el peso de términos menos frecuentes en el corpus. |
| `|D|` | Longitud del documento en tokens. |
| `avgdl` | Longitud media de los documentos del corpus. |
| `k1` | Controla la saturación de la frecuencia de término. |
| `b` | Controla la normalización por longitud documental. |

Esta explicación corresponde al fundamento teórico de BM25. En la implementación del proyecto se utiliza `rank_bm25.BM25Okapi` cuando la dependencia está disponible. El código no fija explícitamente `k1` ni `b` al instanciar esa clase; por tanto, esos valores dependen de los valores por defecto de la librería instalada. Además, el repositorio incluye una implementación local de reserva (`LocalBM25Okapi`) con `k1 = 1.5` y `b = 0.75`, usada solo si no se puede importar `rank_bm25`.

La puntuación BM25 debe interpretarse como una medida relativa de relevancia léxica dentro de un índice concreto, no como una probabilidad. Una puntuación más alta indica mayor coincidencia ponderada con la consulta, pero no garantiza que el chunk responda semánticamente a la pregunta completa. BM25 tampoco resuelve por sí solo sinónimos, paráfrasis o relaciones conceptuales cuando los términos de la consulta no aparecen en los chunks.

## 5. Organización del código y responsabilidades

La fase BM25 está encapsulada en `src/indexing/bm25/`.

| Componente | Ruta | Responsabilidad | Entradas | Salidas | Dependencias |
| ---------- | ---- | --------------- | -------- | ------- | ------------ |
| Paquete BM25 | `src/indexing/bm25/__init__.py` | Exporta las clases públicas principales. | Módulos internos. | `BM25Indexer`, `BM25Retriever`. | `builder.py`, `retriever.py`. |
| Configuración | `src/indexing/bm25/config.py` | Define versión, tokenizer y parámetros de filtrado. | Valores por defecto del código. | `BM25Config`. | `dataclasses`. |
| Tokenización | `src/indexing/bm25/tokenizer.py` | Normaliza y tokeniza texto en español de forma simple. | Texto de chunks o queries. | Lista de tokens. | `re`, `unicodedata`. |
| Construcción | `src/indexing/bm25/builder.py` | Carga chunks, filtra, tokeniza, construye corpus BM25 y persiste índice. | `chunks.json` o directorio de salidas. | `BM25BuildResult`, índice persistido. | `rank_bm25`, `schemas.py`, `storage.py`, `tokenizer.py`. |
| Esquemas | `src/indexing/bm25/schemas.py` | Define estructuras internas del índice y resultados de construcción. | Datos normalizados. | `IndexedChunk`, `BM25IndexData`, `BM25BuildResult`. | `dataclasses`. |
| Persistencia | `src/indexing/bm25/storage.py` | Guarda y carga artefactos del índice. | `BM25IndexData`, directorio. | Pickle y JSON. | `pickle`, `json`, `pathlib`. |
| Recuperación | `src/indexing/bm25/retriever.py` | Ejecuta búsquedas BM25 y construye resultados. | Índice cargado, query, filtros. | Lista de resultados BM25. | `BM25Indexer`, tokenizer, esquemas. |
| CLI BM25 | `src/indexing/bm25/cli.py` | Expone indexación y búsqueda desde línea de comandos. | Argumentos CLI. | Índice o resultados JSON por consola. | `argparse`, `BM25Indexer`, `BM25Retriever`. |

Los puntos de entrada reales son:

```bash
python -m src.indexing.bm25.cli index-file --input "outputs/NombreDocumento/chunks.json" --output data/indexes/bm25
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
python -m src.indexing.bm25.cli search --index data/indexes/bm25 --query "que incluye el mantenimiento" --top-k 10
```

Además, `src/cli.py` integra la construcción BM25 dentro del comando `pipeline`, que ejecuta procesamiento documental, chunking e indexación BM25 salvo que se use `--skip-bm25`.

## 6. Modelo de datos de entrada

La entrada estándar del indexador BM25 es `chunks.json`, generado por `src/chunking/chunker.py`. El indexador no usa directamente `document_limpio.md`; consume el resultado estructurado de chunking.

Un ejemplo simplificado y anonimizado coherente con el formato real es:

```json
{
  "document_id": "documento_corporativo",
  "source_file": "documento_corporativo.pdf",
  "file_hash_sha256": "hash_anonimizado",
  "security_level": {
    "id": 1,
    "label": "A"
  },
  "chunking_version": "1.0",
  "chunking_strategy": "semantic_hierarchical_hybrid",
  "chunks": [
    {
      "chunk_id": "documento_corporativo::0001",
      "document_id": "documento_corporativo",
      "source_file": "documento_corporativo.pdf",
      "file_hash_sha256": "hash_anonimizado",
      "pages": [1, 2],
      "section_path": ["Contrato", "Mantenimiento"],
      "content": "Texto principal del fragmento...",
      "content_for_embedding": "Texto preparado para embeddings...",
      "content_for_bm25": "documento_corporativo.pdf Contrato Mantenimiento Texto principal del fragmento...",
      "security_level": "A",
      "security_level_id": 1,
      "token_count": 120,
      "char_count": 830,
      "should_index": true
    }
  ]
}
```

El indexador BM25 utiliza como texto indexable el campo configurado en `BM25Config.field_used`, cuyo valor por defecto es `content_for_bm25`. Si ese campo no existe o está vacío, `BM25Indexer._chunk_to_indexed` usa como alternativa `content`.

Los campos realmente utilizados son:

| Campo | Uso en BM25 |
| ----- | ----------- |
| `chunk_id` | Identificador obligatorio del chunk indexado. Si falta, el chunk se descarta. |
| `document_id` | Se conserva para trazabilidad y filtros. |
| `source_file` | Se conserva para trazabilidad y filtros. |
| `content_for_bm25` | Campo principal de indexación léxica. |
| `content` | Campo alternativo si falta `content_for_bm25`; también se devuelve como contenido visible del resultado. |
| `pages` | Metadato conservado para contextualización. |
| `section_path` | Metadato conservado para contextualización y filtros. |
| `security_level` | Metadato conservado. |
| `security_level_id` | Metadato conservado y usado por filtros cuando se solicitan. |
| `chunking_version` | Metadato conservado para compatibilidad. |
| `should_index` | Si vale `false`, el chunk se excluye del índice. |

Los campos `content_for_embedding`, `token_count`, `char_count`, `file_hash_sha256` y otros metadatos del nivel raíz no intervienen directamente en el cálculo BM25 según la implementación actual. La separación entre contenido recuperable y metadatos permite puntuar por coincidencia textual y, al mismo tiempo, devolver información suficiente para trazabilidad, filtrado o construcción de contexto.

## 7. Construcción del índice BM25

La construcción del índice se implementa en `BM25Indexer`.

```text
Archivo o directorio de chunks
    ↓
Carga y validación JSON
    ↓
Selección de chunks candidatos
    ↓
Extracción de content_for_bm25 o content
    ↓
Eliminación de líneas repetidas consecutivas para tokenizar
    ↓
Tokenización léxica
    ↓
Filtrado por longitud, tokens y should_index
    ↓
Construcción del corpus tokenizado
    ↓
Creación de BM25Okapi
    ↓
Asociación entre posición del corpus y IndexedChunk
    ↓
Persistencia de artefactos
```

### Carga de chunks

`BM25Indexer.load_chunks_file` acepta dos formas de JSON: un objeto con clave `chunks` o una lista directa de chunks. Si el JSON está mal formado, lanza `ValueError`. Si la estructura no contiene una lista válida, también lanza `ValueError`. Los elementos que no son diccionarios se filtran.

Esta decisión permite cierta tolerancia ante formatos de prueba, pero el contrato operativo del pipeline sigue siendo el archivo `chunks.json` producido por chunking.

### Indexación individual y por lote

`build_from_file` indexa un único archivo `chunks.json`. `build_from_directory` busca archivos `**/chunks.json` dentro del directorio de entrada. Si no encuentra ninguno, aplica una ruta de compatibilidad y carga archivos `*.json` cuyo nombre termine en `.json`.

La indexación por lote reconstruye el índice completo en memoria a partir de los archivos encontrados. No se ha identificado actualización incremental ni mezcla selectiva de documentos sobre un índice ya existente.

### Selección del texto indexable

El campo principal es `content_for_bm25`. Si no está disponible, se usa `content`. Esta estrategia conserva compatibilidad con chunks que no tengan campo especializado, aunque reduce el control sobre el texto indexado.

En el chunker real, `content_for_bm25` se genera combinando información contextual, como `source_file`, `section_path` y el contenido del fragmento. Esto hace que BM25 pueda recuperar por términos que no estén solo en el cuerpo del texto, sino también en el contexto documental preparado específicamente para recuperación léxica.

### Filtrado de chunks

Antes de incorporar un chunk al corpus, `_chunk_to_indexed` aplica varias condiciones:

| Condición | Motivo de descarte |
| --------- | ------------------ |
| `should_index is False` | `should_index_false` |
| Texto vacío tras limpieza básica | `empty_content` |
| Longitud textual inferior a `min_chars` | `below_min_chars` |
| Número de tokens inferior a `min_tokens` | `below_min_tokens` |
| Ausencia de `chunk_id` | `missing_chunk_id` |

Si después del filtrado no queda ningún chunk válido, `build_from_file` y `build_from_directory` lanzan `ValueError("No hay chunks validos para indexar en BM25.")`.

### Construcción del corpus

Cada chunk válido se transforma en un `IndexedChunk`, que conserva el contenido original, el texto usado para indexar, la lista de tokens, metadatos y banderas de calidad. El corpus BM25 se construye como una lista de listas de tokens:

```text
[
  ["contrato", "mantenimiento", "renovacion"],
  ["modulo", "erp", "version", "2.1"],
  ["proteccion", "datos", "rgpd"]
]
```

La posición de cada lista de tokens se mantiene alineada con la posición del `IndexedChunk` correspondiente. Esta asociación es esencial: BM25 calcula puntuaciones por posición del corpus y el recuperador debe reconstruir el chunk original, sus metadatos y su contenido visible.

### Limitaciones del proceso de construcción

La construcción es local y completa. No hay en el código versionado avanzado del índice, actualización incremental, comprobación automática de hashes de documentos ni validación cruzada entre el índice BM25 y el índice vectorial. La coherencia se mantiene reconstruyendo los artefactos cuando cambian los chunks o la configuración relevante.

## 8. Preprocesamiento léxico y tokenización

El preprocesamiento está implementado en `SpanishBM25Tokenizer`.

### Transformaciones verificadas

| Transformación | Implementación | Efecto |
| -------------- | -------------- | ------ |
| Reparación simple de mojibake | `_fix_mojibake` intenta `latin1` a `utf-8` | Corrige algunos textos con codificación alterada. |
| Conversión a minúsculas | `text.lower()` | Hace que la búsqueda no dependa de mayúsculas. |
| Normalización de tildes opcional | `normalize_accents=True` por defecto | Convierte, por ejemplo, `protección` en `proteccion`. |
| Tokenización por expresión regular | `TOKEN_RE` | Extrae palabras, números, porcentajes y algunos identificadores técnicos. |
| Filtrado de tokens muy cortos | Se conservan tokens de longitud mayor que 1 o dígitos | Reduce tokens de una sola letra salvo números. |
| Stopwords opcionales | `use_stopwords=False` por defecto | La lista mínima existe, pero no se aplica con la configuración por defecto. |

La expresión regular utilizada es:

```python
r"[a-z0-9]+(?:[_-][a-z0-9]+)*|[a-z]{2,}\d+[a-z0-9_/-]*|\d+(?:[.,]\d+)?%?"
```

Esta tokenización preserva identificadores con guiones bajos o guiones, números y porcentajes. Las pruebas unitarias verifican casos como `rgpd`, `erp`, `crm`, `sga`, `bpm`, `nif`, `es_fl_007_19_v1`, `proteccion` y `datos`.

### Operaciones no implementadas

No se ha identificado stemming, lematización, expansión de sinónimos, corrección ortográfica, análisis morfológico ni eliminación de stopwords en la configuración por defecto. Tampoco hay una normalización específica de términos jurídicos o técnicos más allá de la expresión regular y la normalización de acentos.

### Consecuencias para la recuperación

La conversión a minúsculas y la normalización de acentos reducen diferencias superficiales entre query y corpus. Esto ayuda en consultas donde el usuario omite tildes o escribe términos en una capitalización distinta.

La preservación de números e identificadores compuestos es adecuada para documentos empresariales, porque muchos fragmentos relevantes se localizan por códigos, versiones, referencias internas o siglas. Al mismo tiempo, la ausencia de lematización implica que variantes flexivas pueden no coincidir si no comparten exactamente la misma forma tokenizada.

Las consultas muy cortas dependen de pocos términos y pueden producir rankings sensibles a la frecuencia de esos términos. Las consultas largas en lenguaje natural se reducen a tokens léxicos; si contienen muchas palabras generales, BM25 puede recuperar coincidencias parciales sin comprender la intención completa.

## 9. Parámetros y configuración de BM25

La configuración propia del componente BM25 se define en `src/indexing/bm25/config.py`.

| Parámetro | Ubicación en código o configuración | Valor por defecto | Función | Impacto si aumenta | Impacto si disminuye |
| --------- | ----------------------------------- | ----------------: | ------- | ------------------ | -------------------- |
| `index_version` | `BM25Config.index_version` | `"1.0"` | Identifica la versión del índice persistido. | No aplica como magnitud. | No aplica como magnitud. |
| `tokenizer_version` | `BM25Config.tokenizer_version` | `"spanish_simple_v1"` | Identifica la estrategia de tokenización. | No aplica como magnitud. | No aplica como magnitud. |
| `field_used` | `BM25Config.field_used` | `"content_for_bm25"` | Define el campo textual preferente para indexar. | No aplica como magnitud. | No aplica como magnitud. |
| `normalize_accents` | `BM25Config.normalize_accents` | `True` | Elimina marcas diacríticas para comparar términos con y sin tilde. | Si se activa, reduce sensibilidad a tildes pero puede fusionar formas distintas. | Si se desactiva, exige coincidencia más literal con tildes. |
| `use_stopwords` | `BM25Config.use_stopwords` | `False` | Controla si se elimina una lista mínima de stopwords. | Si se activa, reduce términos frecuentes pero puede eliminar palabras útiles en expresiones fijas. | Si se mantiene desactivado, conserva más texto pero puede ponderar términos poco informativos. |
| `min_chars` | `BM25Config.min_chars` | `20` | Descarta chunks demasiado cortos por caracteres. | Excluye más fragmentos breves, con riesgo de perder referencias compactas. | Incluye más fragmentos, con riesgo de ruido. |
| `min_tokens` | `BM25Config.min_tokens` | `3` | Descarta chunks con pocos tokens. | Excluye más fragmentos, incluidos posibles códigos aislados relevantes. | Permite fragmentos muy pequeños, menos informativos para BM25. |
| `top_k` | `src/indexing/bm25/cli.py`, comando `search` | `10` | Número máximo de resultados devueltos por búsqueda CLI. | Aumenta cobertura y coste de revisión. | Reduce ruido, pero puede perder resultados relevantes. |
| `bm25_top_k` híbrido | `src/retrieval/hybrid/config.py` y CLI híbrida | Configurado en retrieval híbrido | Número de candidatos BM25 para fusión. | Aumenta candidatos para RRF y posible recall. | Reduce coste, pero puede limitar la fusión. |

Los parámetros `k1` y `b` no se exponen en `BM25Config` ni en la CLI BM25. Cuando se usa `rank_bm25.BM25Okapi`, el proyecto no los configura explícitamente. Solo la implementación local de reserva declara `k1 = 1.5` y `b = 0.75`.

El equilibrio principal se produce entre especificidad y cobertura. Umbrales demasiado altos de tamaño pueden excluir fragmentos cortos pero útiles; umbrales demasiado bajos pueden introducir ruido. Un `top_k` mayor ofrece más candidatos, especialmente útil para retrieval híbrido, pero aumenta el coste de fusión, reranking y construcción posterior de contexto.

## 10. Persistencia, carga y gestión de artefactos

La persistencia se implementa en `src/indexing/bm25/storage.py`. El directorio típico documentado y usado por la CLI es `data/indexes/bm25/`.

Los artefactos reales son:

| Archivo | Contenido | Formato |
| ------- | --------- | ------- |
| `bm25_index.pkl` | Objeto BM25 serializado. | Pickle |
| `bm25_chunks.json` | Lista de `IndexedChunk` serializados. | JSON |
| `bm25_config.json` | Configuración `BM25Config` utilizada. | JSON |
| `bm25_stats.json` | Estadísticas de construcción. | JSON |

`save_index` crea el directorio de salida si no existe y escribe los cuatro archivos. `load_index` exige que el directorio exista y que estén presentes todos los artefactos. Si falta el directorio o alguno de los archivos, se lanza `FileNotFoundError`.

Las estadísticas incluyen, entre otros campos, versión del índice, versión de chunking detectada, campo indexado, versión del tokenizer, fecha de creación, número de chunks totales, indexados y omitidos, motivos de descarte, archivos fuente y estadísticas de tokens.

Un ejemplo simplificado de configuración persistida es:

```json
{
  "index_version": "1.0",
  "tokenizer_version": "spanish_simple_v1",
  "field_used": "content_for_bm25",
  "normalize_accents": true,
  "use_stopwords": false,
  "min_chars": 20,
  "min_tokens": 3
}
```

### Requisitos de regeneración

Debe reconstruirse el índice BM25 cuando cambie cualquiera de estos elementos:

| Cambio | Requiere regenerar BM25 | Motivo |
| ------ | ----------------------- | ------ |
| Contenido de `document_limpio.md` | Sí, tras regenerar chunks | Cambia el texto que llegará a `chunks.json`. |
| Estrategia de chunking | Sí | Cambian unidades, límites, IDs o metadatos. |
| `content_for_bm25` o `content` | Sí | Cambia el corpus léxico. |
| `chunk_id` | Sí | Cambia la trazabilidad y la fusión por `chunk_id`. |
| Tokenización | Sí | Cambian tokens, frecuencias e IDF. |
| `min_chars` o `min_tokens` | Sí | Cambia qué chunks entran en el corpus. |
| Parámetros internos de BM25 | Sí | Cambian las puntuaciones. |
| Metadatos usados para filtros | Recomendable | Los resultados podrían quedar desalineados con filtros posteriores. |
| Solo cambios en documentación | No | No afectan al corpus ni al índice. |

Si se modifica el índice BM25 pero no el índice vectorial, el retrieval híbrido puede combinar rankings generados sobre conjuntos de chunks no equivalentes. Para mantener coherencia, cuando cambie `chunks.json` deben regenerarse BM25 y embeddings.

## 11. Proceso de consulta y ranking

La búsqueda se implementa en `BM25Retriever.search`.

```text
Query del usuario
    ↓
Tokenización con SpanishBM25Tokenizer
    ↓
Cálculo de puntuaciones BM25
    ↓
Filtrado de resultados sin coincidencia útil
    ↓
Aplicación de filtros por campos o metadatos
    ↓
Ordenación descendente por score
    ↓
Selección top_k
    ↓
Construcción de resultados con contenido y metadatos
```

Si la query tokenizada queda vacía, se devuelve una lista vacía. Para cada chunk, el recuperador obtiene la puntuación BM25. Si la puntuación es menor o igual que cero, aplica una puntuación mínima de reserva mediante `_lexical_floor_score`, basada en el solapamiento exacto entre tokens de query y tokens del chunk. Si no hay solapamiento, el chunk se excluye.

Después se aplican filtros, si se han recibido. Los candidatos se ordenan por puntuación descendente y se devuelven hasta `top_k`.

Un resultado BM25 simplificado tiene esta estructura:

```json
{
  "chunk_id": "documento_corporativo::0001",
  "document_id": "documento_corporativo",
  "source_file": "documento_corporativo.pdf",
  "content": "Texto principal del fragmento recuperado...",
  "score": 7.42,
  "rank": 1,
  "retriever": "bm25",
  "metadata": {
    "pages": [1, 2],
    "section_path": ["Contrato", "Mantenimiento"],
    "security_level": "A",
    "security_level_id": 1,
    "chunking_version": "1.0",
    "quality_flags": []
  }
}
```

### Interpretación de los resultados

Una puntuación superior indica que, dentro del índice cargado y para esa query concreta, el chunk tiene mayor coincidencia léxica ponderada. No debe interpretarse como probabilidad ni como garantía de respuesta correcta.

BM25 puede recuperar muy bien fragmentos con términos exactos, siglas, referencias o códigos. Sin embargo, puede fallar cuando la consulta expresa la misma idea con sinónimos, paráfrasis o términos ausentes del documento. En el flujo híbrido, esta limitación se compensa parcialmente combinando el ranking BM25 con el ranking vectorial mediante RRF.

Los metadatos del resultado son importantes porque permiten situar el fragmento en el documento, mostrar fuentes y aplicar restricciones en capas posteriores. Sin esos metadatos, el sistema podría recuperar texto útil pero perder trazabilidad.

## 12. Filtros por metadatos y control de acceso

`BM25Retriever.search` acepta un parámetro opcional `filters`. La función `_matches_filters` comprueba cada filtro contra atributos directos del `IndexedChunk` y, si no existen como atributos, contra `chunk.metadata`.

Los filtros soportados son genéricos: cualquier clave que exista como atributo del chunk o dentro de `metadata` puede evaluarse por igualdad o pertenencia. En la práctica, los campos disponibles en los chunks indexados son:

| Campo filtrable | Origen | Aplicación |
| --------------- | ------ | ---------- |
| `chunk_id` | Atributo de `IndexedChunk` | Igualdad o pertenencia. |
| `document_id` | Atributo de `IndexedChunk` | Igualdad o pertenencia. |
| `source_file` | Atributo de `IndexedChunk` | Igualdad o pertenencia. |
| `pages` | `metadata` | Igualdad o pertenencia exacta según valor recibido. |
| `section_path` | `metadata` | Igualdad o pertenencia exacta según valor recibido. |
| `security_level` | `metadata` | Igualdad o pertenencia. |
| `security_level_id` | `metadata` | Igualdad o pertenencia. |
| `chunking_version` | `metadata` | Igualdad o pertenencia. |
| `should_index` | `metadata` | Conservado en metadatos de chunks indexados. |

No existe en el recuperador BM25 independiente un sistema completo de control de acceso. El campo `security_level_id` se conserva y puede filtrarse si el llamador pasa filtros adecuados, pero BM25 por sí solo no calcula permisos de usuario.

El control más específico de seguridad se observa en recuperación híbrida, donde los filtros soportados incluyen `document_id`, `source_file`, `security_level_id` y `chunking_version`, y puede aplicarse un máximo nivel de seguridad. Por tanto, debe distinguirse entre metadatos de seguridad disponibles en BM25 y enforcement de acceso implementado en capas posteriores.

## 13. Integración con embeddings y retrieval híbrido

La integración con embeddings está implementada mediante el módulo `src/retrieval/hybrid/`. BM25 y embeddings son índices separados:

| Componente | Campo textual principal | Persistencia | Rol |
| ---------- | ---------------------- | ------------ | --- |
| BM25 | `content_for_bm25` con fallback a `content` | `data/indexes/bm25/` | Recuperación léxica. |
| Embeddings | `content_for_embedding` | ChromaDB en `data/indexes/chroma/` | Recuperación semántica. |

`HybridRetriever` carga un `BM25Retriever` y un recuperador vectorial. Ejecuta ambas búsquedas con sus respectivos `top_k` y fusiona los rankings mediante Reciprocal Rank Fusion. RRF trabaja sobre posiciones de ranking y agrupa por `chunk_id`, no mediante suma directa de puntuaciones BM25 y vectoriales.

La fusión añade información de trazabilidad en el campo `fusion`, incluyendo rankings, puntuaciones originales y recuperadores que han encontrado cada chunk. Esta información no forma parte del resultado BM25 independiente, sino del resultado híbrido.

El repositorio también incluye reranking en el flujo híbrido mediante BGE cuando está configurado. Esta fase opera sobre candidatos ya recuperados y fusionados; no forma parte del índice BM25. En la generación con Ollama, el contexto se construye a partir de chunks recuperados, normalmente mediante el flujo híbrido, etiquetando evidencias y preservando fuentes.

La utilidad técnica de combinar BM25 y embeddings es complementaria: BM25 favorece términos exactos y referencias explícitas; embeddings favorece similitud semántica. El código implementa esta combinación por ranking, no por normalización directa de puntuaciones heterogéneas.

## 14. Decisiones técnicas y justificación

| Decisión implementada | Evidencia en código | Problema que resuelve | Ventajas | Limitaciones o riesgos | Impacto sobre el RAG |
| --------------------- | ------------------- | --------------------- | -------- | ---------------------- | -------------------- |
| Indexar chunks en lugar de documentos completos | `BM25Indexer.load_chunks_file`, `IndexedChunk` | Evita unidades demasiado largas para recuperación y generación. | Mayor granularidad y trazabilidad. | Puede perder contexto si el chunking no conserva estructura. | Mejora la adecuación del contexto recuperado. |
| Usar `content_for_bm25` como campo preferente | `BM25Config.field_used` | Permite preparar texto específico para búsqueda léxica. | Incluye contexto documental útil para coincidencia. | Si el campo se genera mal, el ranking se degrada. | Afecta directamente a términos recuperables. |
| Usar `rank_bm25.BM25Okapi` con fallback local | `builder.py`, import condicional | Evita depender exclusivamente de una librería en tiempo de ejecución. | Mantiene funcionalidad básica si falta la dependencia. | La variante local puede no ser idéntica a la librería. | Asegura continuidad operativa del índice léxico. |
| Tokenizador simple en español | `SpanishBM25Tokenizer` | Normaliza diferencias superficiales y extrae tokens técnicos. | Preserva siglas, números e identificadores comunes. | No comprende morfología ni sinónimos. | Determina coincidencias posibles entre query y corpus. |
| Normalización de acentos por defecto | `BM25Config.normalize_accents=True` | Reduce fallos por escritura sin tildes. | Mayor tolerancia a consultas informales. | Puede fusionar términos que deberían distinguirse. | Aumenta coincidencias léxicas en español. |
| No eliminar stopwords por defecto | `BM25Config.use_stopwords=False` | Evita perder palabras que formen parte de expresiones relevantes. | Conserva texto completo para consultas literales. | Puede introducir términos poco discriminativos. | Favorece fidelidad léxica frente a simplificación. |
| Persistencia en cuatro artefactos | `storage.py` | Separa índice, chunks, config y estadísticas. | Facilita carga, inspección y reproducibilidad. | No incluye validación automática de compatibilidad con embeddings. | Permite búsquedas rápidas y auditoría básica. |
| Filtrado flexible por metadatos | `BM25Retriever._matches_filters` | Permite restringir resultados sin modificar el índice. | Reutilizable para varios campos. | No valida semántica ni permisos por sí mismo. | Útil para retrieval híbrido y búsquedas acotadas. |
| Fusión por RRF en híbrido | `src/retrieval/hybrid/rrf.py` | Evita comparar directamente scores heterogéneos. | Combina evidencia léxica y semántica por ranking. | Depende de calidad y tamaño de candidatos iniciales. | Reduce dependencia de un único recuperador. |

## 15. Robustez, errores y casos límite

La implementación incorpora varios mecanismos de robustez:

| Mecanismo | Evidencia | Fallo que evita |
| --------- | --------- | --------------- |
| Validación de JSON malformado | `load_chunks_file` captura `json.JSONDecodeError` | Evita construir índices sobre archivos corruptos. |
| Validación de estructura | `load_chunks_file` exige lista de chunks | Evita interpretar formatos incompatibles. |
| Filtrado de elementos no diccionario | `load_chunks_file` | Evita errores por elementos inválidos dentro de la lista. |
| Descarte de chunks vacíos | `_chunk_to_indexed` | Evita documentos sin contenido en el corpus. |
| Descarte por longitud mínima | `min_chars`, `min_tokens` | Reduce ruido de fragmentos insuficientes. |
| Respeto de `should_index=false` | `_chunk_to_indexed` | Permite excluir chunks marcados por la fase anterior. |
| Validación de índice vacío | `build_from_file`, `build_from_directory` | Evita persistir índices sin chunks válidos. |
| Requisito de artefactos completos al cargar | `load_index` | Evita búsquedas sobre índices incompletos. |
| Query vacía tokenizada | `BM25Retriever.search` devuelve `[]` | Evita cálculos sin términos válidos. |
| Filtros sin coincidencias | `_matches_filters` | Devuelve lista vacía sin fallar. |
| Banderas de calidad | `_quality_flags` | Señala posibles problemas como texto ilegible o repetición. |

Las banderas de calidad verificadas son `contains_ilegible_marker`, `contains_placeholder_line` y `low_vocabulary_repetition`. Estas no bloquean la indexación; se conservan en los resultados para trazabilidad.

### Limitaciones actuales

Las principales limitaciones observables son:

| Limitación | Justificación a partir del código | Consecuencia |
| ---------- | --------------------------------- | ------------ |
| Dependencia de coincidencia léxica | BM25 trabaja sobre tokens exactos. | Puede fallar con sinónimos, paráfrasis o términos ausentes. |
| Sin stemming ni lematización | No aparecen en `SpanishBM25Tokenizer`. | Variantes flexivas pueden no coincidir. |
| Sin expansión de consultas | No hay módulo de expansión BM25. | Consultas pobres pueden recuperar pocos candidatos. |
| Sin actualización incremental | Solo existen `build_from_file` y `build_from_directory`. | Cambios en chunks requieren reconstrucción completa. |
| Sin control de acceso autónomo | BM25 solo filtra si se le pasan filtros. | La seguridad real depende de capas superiores. |
| Sensibilidad a chunking | El índice se construye desde `chunks.json`. | Chunks mal segmentados degradan BM25. |
| Sin evaluación BM25 específica automatizada amplia | Las pruebas validan comportamiento funcional, no métricas de calidad documental. | No se pueden afirmar mejoras cuantitativas. |
| Dependencia de serialización pickle | `bm25_index.pkl` usa pickle. | Puede haber problemas de compatibilidad entre versiones de librerías o Python. |

### Aspectos pendientes de confirmar

Los siguientes puntos no deben interpretarse como funcionalidades implementadas ni como decisiones cerradas del proyecto:

| Aspecto pendiente de confirmar | Motivo |
| ------------------------------ | ------ |
| Valores efectivos de `k1` y `b` cuando se usa `rank_bm25.BM25Okapi` | El proyecto no los fija explícitamente; dependen de la versión de la librería instalada. |
| Política definitiva de control de acceso en búsquedas BM25 independientes | BM25 conserva metadatos de seguridad y aplica filtros si se le pasan, pero no implementa permisos de usuario. |
| Estrategia de compatibilidad entre versiones futuras de índice | Existen `index_version` y `tokenizer_version`, pero no se observa una validación avanzada de migraciones. |
| Criterios cuantitativos de calidad BM25 | Las pruebas cubren comportamiento funcional, no una evaluación experimental de precisión, recall o MRR sobre un dataset validado. |

## 16. Uso operativo y ejemplos de ejecución

### Requisitos previos

El componente BM25 requiere las dependencias del proyecto instaladas:

```bash
pip install -r requirements.txt
```

`requirements.txt` incluye `rank-bm25>=0.2.2`. No se han identificado variables de entorno específicas para configurar el tokenizador BM25, `min_chars`, `min_tokens`, `k1` o `b`. Las variables de entorno relacionadas con recuperación híbrida sí pueden afectar al número de candidatos usados después por el flujo híbrido.

### Indexar un archivo de chunks

```bash
python -m src.indexing.bm25.cli index-file --input "outputs/NombreDocumento/chunks.json" --output data/indexes/bm25
```

Este comando carga un único `chunks.json`, construye el corpus BM25 y escribe los artefactos en el directorio indicado. Si el proceso termina correctamente, la CLI muestra un mensaje con el número de chunks indexados y la ruta resuelta.

### Indexar un directorio de documentos

```bash
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
```

Este comando busca archivos `chunks.json` bajo `outputs` y construye un índice conjunto. Es el modo coherente con un corpus documental ya procesado y chunked.

### Buscar en el índice

```bash
python -m src.indexing.bm25.cli search --index data/indexes/bm25 --query "que incluye el mantenimiento" --top-k 10
```

La salida de búsqueda se imprime como JSON con los resultados BM25. Cada resultado incluye `chunk_id`, `document_id`, `source_file`, `content`, `score`, `rank`, `retriever` y `metadata`.

### Pipeline general

`src/cli.py` integra BM25 en el pipeline completo:

```bash
python -m src.cli pipeline
python -m src.cli pipeline --force
python -m src.cli pipeline --security-level D
python -m src.cli pipeline --skip-bm25
python -m src.cli pipeline --bm25-output data/indexes/bm25
```

Según la implementación actual, el pipeline construye BM25 por defecto tras procesar y chunkear documentos. La opción `--skip-bm25` lo desactiva. Existe también el argumento `--build-bm25`, pero el comportamiento observado en el código es que BM25 se ejecuta salvo que se indique explícitamente `--skip-bm25`.

### Retrieval híbrido con BM25

Un ejemplo operativo del recuperador híbrido es:

```bash
python -m src.retrieval.hybrid.cli search --query "¿Cómo se renueva el contrato de mantenimiento?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --bm25-top-k 30 --embedding-top-k 30 --final-top-k 10 --show-fusion-details
```

En este caso, BM25 aporta candidatos léxicos al proceso de fusión. La disponibilidad y coherencia del índice BM25 son necesarias para que esa rama del retrieval híbrido funcione correctamente cuando no se permite ejecución parcial.

## 17. Relación con la calidad final del sistema RAG

BM25 influye en la calidad final del sistema porque determina una parte de los candidatos que llegarán a recuperación híbrida, reranking y generación. Su impacto depende de varios factores:

| Factor | Impacto |
| ------ | ------- |
| Calidad de `content_for_bm25` | Determina qué términos exactos pueden recuperarse. |
| Granularidad de chunks | Afecta al equilibrio entre precisión del fragmento y contexto disponible. |
| Tokenización | Define qué se considera coincidencia léxica. |
| Metadatos preservados | Permiten trazabilidad, filtros y presentación de fuentes. |
| `top_k` de candidatos | Controla cobertura frente a coste y ruido. |
| Coherencia con embeddings | Evita que RRF combine resultados de corpus desalineados. |

Un índice BM25 bien alineado con los chunks ayuda a recuperar referencias exactas que podrían perderse en una búsqueda puramente semántica. Sin embargo, también puede introducir candidatos que coinciden en términos pero no responden a la intención completa de la pregunta. Por ese motivo, en el flujo híbrido implementado BM25 se combina con embeddings y, cuando está configurado, con reranking posterior.

La generación final con LLM depende de que el contexto recuperado contenga información suficiente y trazable. Si BM25 recupera chunks demasiado parciales, obsoletos o desalineados con embeddings, aumenta el riesgo de respuestas incompletas. Si conserva buenos metadatos y el chunking mantiene coherencia documental, contribuye a respuestas más verificables mediante fuentes.

## 18. Recomendaciones de evolución futura

Las siguientes mejoras se plantean como recomendaciones, no como funcionalidades ya implementadas:

| Recomendación | Problema que resolvería | Módulo afectado | Beneficio esperado | Riesgo o coste | Prioridad | Criterio de validación |
| ------------- | ----------------------- | --------------- | ------------------ | -------------- | --------- | ---------------------- |
| Evaluación automática de BM25 con preguntas y ground truth | Falta de métricas específicas de calidad léxica. | `tests/`, `data/evaluation/`, BM25 CLI | Medir recall, MRR o hits por consulta. | Requiere construir dataset representativo. | Alta | Informe reproducible con métricas por versión del índice. |
| Versionado explícito de artefactos y compatibilidad | Riesgo de cargar índices obsoletos tras cambios de chunks o tokenizer. | `storage.py`, `config.py` | Detectar desalineaciones antes de buscar. | Añade validaciones y mantenimiento de versiones. | Alta | Error claro cuando config/corpus no coincide con versión esperada. |
| Regeneración selectiva o incremental | Reconstrucción completa ante cualquier cambio. | `builder.py`, almacenamiento | Reducir tiempo de actualización en corpus grande. | Mayor complejidad y riesgo de inconsistencias. | Media | Pruebas que actualicen un documento sin alterar el resto. |
| Análisis de consultas sin resultados | Falta de diagnóstico cuando BM25 devuelve vacío. | `retriever.py`, CLI | Identificar problemas de tokenización o vocabulario. | Requiere logging o reportes adicionales. | Media | Registro de tokens de query y motivo de ausencia. |
| Mejora controlada de tokenización de dominio | Sensibilidad a términos compuestos o formatos específicos. | `tokenizer.py` | Mejor coincidencia en códigos, referencias y productos. | Puede romper compatibilidad de índices existentes. | Media | Tests con corpus de términos técnicos reales anonimizados. |
| Diccionario de sinónimos controlado | BM25 no recupera paráfrasis. | Capa previa a query o retrieval híbrido | Mejor cobertura en consultas frecuentes. | Riesgo de expandir consultas con términos ambiguos. | Baja | Comparación antes/después sobre dataset validado. |
| Validación estructural previa a indexación | Dependencia de chunks correctamente formados. | `builder.py`, tests | Mensajes más accionables ante campos ausentes. | Puede hacer más estricta la carga. | Media | Tests con chunks incompletos y errores esperados. |
| Auditoría de duplicados entre chunks | Posible redundancia en corpus. | `builder.py`, chunking | Reducir resultados repetidos. | Puede eliminar contenido que parece duplicado pero tiene contexto distinto. | Baja | Reporte de duplicados sin descarte automático inicial. |

## 19. Conclusión

La fase BM25 del proyecto proporciona recuperación léxica persistente sobre los chunks generados por el pipeline documental. Su implementación se basa en `rank_bm25.BM25Okapi`, con una implementación local de reserva, y utiliza una tokenización simple adaptada a español y a identificadores técnicos.

Las decisiones más relevantes son indexar chunks en lugar de documentos completos, usar `content_for_bm25` como campo principal, conservar metadatos de trazabilidad, persistir artefactos separados y combinar BM25 con embeddings mediante retrieval híbrido por RRF. Estas decisiones permiten recuperar contenido por coincidencia exacta y mantener la relación entre resultado, documento fuente y sección.

Sus principales limitaciones derivan de la propia naturaleza léxica de BM25: no comprende sinónimos, no resuelve paráfrasis y depende de la calidad del chunking y de la tokenización. Además, la implementación actual no ofrece actualización incremental ni control de acceso autónomo dentro del recuperador BM25 independiente.

Para mantener la compatibilidad del sistema RAG, cualquier cambio en limpieza, chunking, campos textuales, tokenización, identificadores o metadatos debe evaluarse junto con BM25, embeddings y retrieval híbrido. Cuando cambien los chunks o su representación indexable, el índice BM25 debe regenerarse para evitar búsquedas sobre un corpus obsoleto.
