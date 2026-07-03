# Decisiones tecnicas y limitaciones del sistema RAG

## 1. Introduccion

Este documento analiza de forma transversal las decisiones tecnicas, los compromisos de diseno y las limitaciones actuales del sistema RAG corporativo implementado en este repositorio. Su proposito es servir como una fuente de referencia para la memoria final del Trabajo de Fin de Grado, conectando las fases ya documentadas de extraccion, limpieza, chunking, indexacion, retrieval, generacion y validacion.

Un sistema RAG no es un componente aislado, sino una arquitectura compuesta por decisiones encadenadas. La calidad de la respuesta final depende de la interaccion entre fases: la extraccion condiciona el texto disponible, la limpieza afecta a la segmentacion, el chunking determina la unidad de indexacion, los indices condicionan el retrieval, el retrieval define el contexto y la generacion solo puede fundamentarse en la evidencia recuperada.

Por esta razon, una decision local puede afectar a dimensiones distintas del sistema: calidad del retrieval, coste de indexacion, trazabilidad documental, seguridad, reproducibilidad, mantenibilidad o riesgo de respuestas no fundamentadas. Por ejemplo, modificar el formato de `chunks.json` no afecta solo al chunking, sino tambien a BM25, embeddings, filtros, fusion hibrida, reranking y generacion.

El documento distingue explicitamente entre:

- **Implementacion verificada**: comportamiento confirmado en codigo, configuracion, tests, artefactos o documentacion tecnica del repositorio.
- **Decision tecnica verificable**: eleccion observable en la arquitectura o en la implementacion.
- **Justificacion tecnica razonada**: explicacion profesional de por que una decision implementada puede ser adecuada, sin afirmar que esa fuera necesariamente la motivacion historica del desarrollo.
- **Limitacion verificable**: restriccion derivada de la implementacion actual o de la ausencia de mecanismos necesarios.
- **Recomendacion futura**: mejora propuesta que no debe interpretarse como funcionalidad existente.
- **Aspecto pendiente de confirmar**: punto cuyo alcance o intencion no puede demostrarse de forma suficiente con el estado actual del repositorio.

Este analisis no sustituye a una evaluacion experimental. Complementa la documentacion tecnica del sistema describiendo las dependencias entre componentes, los contratos que deben preservarse y los riesgos de evolucion. Las afirmaciones sobre rendimiento, calidad o escalabilidad se formulan de manera prudente y solo se presentan como medidas cuando existen artefactos o codigo que las respalden.

## 2. Vision arquitectonica global

La arquitectura real del sistema se organiza como un pipeline por fases. El flujo implementado puede representarse de forma sintetica asi:

```text
PDFs corporativos
    |
    v
Extraccion con OpenAI desde paginas PDF
    |
    v
document_raw.md
    |
    v
Limpieza y canonicalizacion con OpenAI
    |
    v
document_limpio.md + document_metadata.json
    |
    v
Chunking semantico/jerarquico/hibrido
    |
    v
chunks.json
    |
    +------------------------------+
    |                              |
    v                              v
Indice BM25 local                  Indice vectorial Chroma + embeddings OpenAI
    |                              |
    +--------------+---------------+
                   |
                   v
Retrieval hibrido con filtros, RRF y reranking opcional/local
                   |
                   v
Construccion de contexto evidencial
                   |
                   v
Generacion con Ollama
                   |
                   v
Respuesta trazable basada en fragmentos recuperados
```

### Responsabilidades de cada capa

La fase de **extraccion y limpieza** se encarga de transformar documentos PDF en texto Markdown usable y de generar metadatos de documento. La implementacion se concentra en `src/extraccion_limpieza/`, con orquestacion desde `src/cli.py` y configuracion desde `src/config.py`.

La fase de **chunking** convierte `document_limpio.md` y `document_metadata.json` en `chunks.json`. La unidad de trabajo pasa de ser el documento completo a fragmentos estructurados que preservan contenido, metadatos, seguridad, identificadores y campos especificos para BM25 y embeddings. Esta fase esta implementada en `src/chunking/chunker.py`.

La fase de **indexacion BM25** crea un indice lexico local a partir de `chunks.json`. La evidencia se encuentra en `src/indexing/bm25/`, especialmente en `builder.py`, `retriever.py`, `tokenizer.py`, `storage.py` y `config.py`.

La fase de **indexacion vectorial** genera embeddings con OpenAI y los persiste en Chroma. Esta responsabilidad esta implementada en `src/indexing/embeddings/`, con configuracion de modelo, dimensiones, coleccion, persistencia y carga de chunks.

La fase de **retrieval hibrido** combina resultados de BM25 y embeddings, aplica filtros por metadatos, fusiona rankings mediante RRF y puede aplicar reranking local con BGE. Esta logica reside en `src/retrieval/hybrid/`.

La fase de **generacion** no accede a los PDFs ni a los Markdown originales. Consume resultados del retrieval, construye un contexto evidencial y llama a Ollama para producir una respuesta en lenguaje natural. La implementacion esta en `src/generation/ollama/`.

### Artefactos entre fases

Los artefactos principales son:

- `document_raw.md`: salida textual inicial de la extraccion.
- `document_limpio.md`: representacion Markdown limpia usada por chunking.
- `document_metadata.json`: metadatos persistentes del documento.
- `chunks.json`: fragmentos estructurados indexables.
- `data/indexes/bm25/`: indice BM25 local y sus metadatos.
- `data/indexes/chroma/`: persistencia de Chroma y metadatos de indexacion vectorial.
- Resultados de retrieval y respuestas: producidos por la CLI hibrida, con formatos de salida configurables en los comandos correspondientes.

Los documentos procesados se almacenan bajo `outputs/`. Los indices se almacenan bajo `data/indexes/`. La CLI usa por defecto `PDFs/` como entrada y `outputs/` como salida, segun `src/config.py` y `.env.example`.

### Independencia y acoplamiento

El sistema muestra independencia modular en el codigo: BM25 no llama a embeddings, embeddings no llama a BM25, y generacion no reconstruye el retrieval. Sin embargo, existe acoplamiento de contrato entre fases. Por ejemplo:

- Chunking depende de `document_limpio.md` y `document_metadata.json`.
- BM25 depende de `chunks.json`, especialmente de `content_for_bm25`.
- Embeddings dependen de `chunks.json`, especialmente de `content_for_embedding`.
- Retrieval hibrido depende de que existan y sean compatibles el indice BM25 y la coleccion vectorial.
- Generacion depende de resultados de retrieval con contenido, metadatos y ranking.

### Cambios que obligan a regenerar artefactos posteriores

Un cambio en una fase puede invalidar artefactos ya generados:

- Cambios en extraccion o limpieza obligan a regenerar `document_limpio.md`, `document_metadata.json`, `chunks.json` e indices.
- Cambios en la estrategia de chunking obligan a regenerar `chunks.json`, BM25 y embeddings.
- Cambios en `content_for_bm25` obligan a reconstruir BM25.
- Cambios en `content_for_embedding`, modelo de embeddings, dimensiones o coleccion obligan a reconstruir la base vectorial.
- Cambios en filtros, ranking, RRF o reranking obligan a revisar pruebas de retrieval y, si cambia el formato de salida, tambien generacion.
- Cambios en prompts de generacion no obligan necesariamente a reindexar, pero si requieren validacion end-to-end.

## 3. Principios de diseno detectados

Los principios siguientes son observables en el repositorio. Cuando se incluye una justificacion, debe entenderse como explicacion tecnica razonada, no como declaracion historica de intencion.

| Principio | Evidencia en el repositorio | Problema que ayuda a resolver | Ventajas | Riesgos o costes | Impacto sobre mantenimiento |
| --- | --- | --- | --- | --- | --- |
| Modularidad por fases | `src/extraccion_limpieza/`, `src/chunking/`, `src/indexing/`, `src/retrieval/`, `src/generation/` | Evitar que todo el pipeline quede acoplado en un unico modulo | Permite probar, ejecutar y sustituir fases de forma mas controlada | Requiere contratos estables entre artefactos | Facilita evolucion si se respetan formatos y dependencias |
| Separacion entre recuperacion y generacion | `src/retrieval/hybrid/` separado de `src/generation/ollama/` | Evitar que el LLM decida directamente sobre el corpus completo | Permite inspeccionar contexto antes de generar | La calidad final sigue dependiendo del retrieval | Permite mejorar retrieval sin modificar necesariamente el generador |
| Persistencia de artefactos intermedios | `outputs/*/document_limpio.md`, `document_metadata.json`, `chunks.json`; indices en `data/indexes/` | Hacer auditable cada transformacion | Favorece trazabilidad y depuracion | Puede dejar artefactos obsoletos si no se regeneran | Exige disciplina de versionado y reconstruccion |
| Trazabilidad documental | Campos `document_id`, `source_file`, `file_hash_sha256`, `pages`, `section_path`, `chunk_id` en chunks | Relacionar respuestas con documentos y fragmentos | Ayuda a justificar evidencias y diagnosticar errores | Si se pierden campos, downstream pierde contexto | Debe preservarse en cambios de schema |
| Configuracion externa | `.env.example`, `src/config.py`, configs en BM25, embeddings, hybrid y Ollama | Evitar valores rigidos en codigo | Facilita adaptar rutas, modelos y parametros | Diferencias entre codigo, `.env.example` y documentacion pueden causar confusion | Requiere mantener configuracion documentada y sincronizada |
| CLI como interfaz operativa | `src/cli.py`, `src/indexing/bm25/cli.py`, `src/indexing/embeddings/cli.py`, `src/retrieval/hybrid/cli.py` | Ejecutar fases sin interfaz grafica ni servicio web | Reproducible en entornos locales y scripts | Menos ergonomico para usuarios no tecnicos | Es adecuado para desarrollo, pruebas y reconstruccion controlada |
| Combinacion lexica y semantica | BM25 en `src/indexing/bm25/`; embeddings en `src/indexing/embeddings/`; fusion en `src/retrieval/hybrid/rrf.py` | Cubrir consultas exactas y consultas conceptuales | Mejora potencial de cobertura | Aumenta complejidad, latencia y mantenimiento | Requiere evaluar pesos, top-k, fusion y reranking |
| Uso de metadatos y filtros | `src/retrieval/hybrid/filters.py`; metadatos en chunks | Permitir restricciones por documento, fuente, seguridad o version de chunking | Aumenta control del retrieval | Filtros mal configurados pueden eliminar evidencia util | Campos de metadatos deben mantenerse compatibles |
| Validacion por modulos | Tests en `tests/` para limpieza, chunking, BM25, embeddings, retrieval y generacion | Detectar regresiones locales | Cubre contratos importantes con fakes y mocks | No equivale a evaluacion empirica completa | Permite evolucionar con menor riesgo si se amplian pruebas |
| Reutilizacion de indices persistentes | `data/indexes/bm25/`, `data/indexes/chroma/` | Evitar recalcular siempre BM25 y embeddings | Reduce coste operativo en ejecuciones repetidas | Riesgo de desincronizacion con outputs | Requiere reconstrucciones explicitas tras cambios relevantes |

## 4. Decisiones tecnicas transversales

La tabla siguiente sintetiza decisiones tecnicas verificables. Las justificaciones incluidas son razonamientos tecnicos derivados de la arquitectura observada.

| Decision | Evidencia en codigo | Problema que resuelve | Justificacion tecnica | Ventajas | Compromisos, riesgos o limitaciones | Impacto sobre el sistema |
| --- | --- | --- | --- | --- | --- | --- |
| Arquitectura modular por fases | `src/cli.py`; carpetas `extraccion_limpieza`, `chunking`, `indexing`, `retrieval`, `generation` | Gestionar un pipeline complejo | Separar responsabilidades reduce acoplamiento interno y facilita pruebas | Permite ejecutar fases individuales | Requiere contratos estrictos entre artefactos | Cambios locales pueden exigir regeneracion downstream |
| Markdown como representacion intermedia limpia | `document_limpio.md`; `src/chunking/chunker.py` | Representar texto estructurado de forma legible | Markdown conserva encabezados y secciones con baja complejidad | Facil de inspeccionar y versionar | No representa perfectamente tablas, imagenes o layout PDF | Condiciona el chunking y la trazabilidad seccional |
| Persistencia de documento bruto y limpio | `FINAL_FILES` en `processor.py`; `document_raw.md`, `document_limpio.md` | Auditar transformaciones de extraccion y limpieza | Separar texto extraido y texto canonicalizado ayuda a diagnosticar errores | Mayor trazabilidad | Aumenta almacenamiento y necesidad de gestionar artefactos obsoletos | Facilita revisar fallos sin repetir todo el pipeline |
| Metadatos en JSON | `document_metadata.json`; `src/extraccion_limpieza/metadata.py` | Separar contenido textual de informacion documental | JSON facilita consumo programatico por chunking e indices | Estructura estable y legible | Cambios de schema afectan a consumidores | Es contrato central para chunks y filtros |
| Chunks en JSON | `chunks.json`; `src/chunking/chunker.py` | Definir unidad indexable estructurada | JSON permite preservar multiples campos por fragmento | Compatible con BM25, embeddings y retrieval | Archivos grandes pueden crecer con corpus extensos | Es el contrato mas critico despues de la limpieza |
| Identificadores de chunk | Campo `chunk_id` en `chunks.json`; uso en BM25, Chroma, RRF | Distinguir fragmentos y deduplicar resultados | La fusion hibrida necesita una clave estable | Permite trazabilidad y deduplicacion | Cambiar IDs invalida correspondencia entre indices | Afecta retrieval, diagnostico y respuestas |
| Hash SHA-256 de documentos | `file_hash_sha256`; registro en `document_registry.json` | Detectar duplicados y versionar origen | Un hash de contenido permite asociar artefactos al PDF fuente | Mejora trazabilidad y evita reprocesos | Cambios minimos del PDF generan nuevo hash | Impacta deduplicacion y consistencia documental |
| Configuracion mediante `.env` | `.env.example`; `src/config.py`; configs especificas | Parametrizar rutas, modelos y limites | Evita recompilar codigo para cambiar entorno | Facilita adaptacion local | Riesgo de divergencia entre entorno y documentacion | Afecta ejecucion completa del pipeline |
| CLI modular | `src/cli.py`; CLIs BM25, embeddings e hybrid | Ejecutar fases separadas y reconstruir artefactos | Adecuado para pipeline academico y reproducible | Control explicito de fases | No ofrece interfaz de usuario final | Facilita pruebas y automatizacion local |
| BM25 local | `src/indexing/bm25/`; dependencia `rank-bm25` | Recuperar coincidencias lexicas | Util para codigos, terminos exactos y nombres propios | No requiere API externa en busqueda | Sensible a tokenizacion y vocabulario | Complementa embeddings en retrieval hibrido |
| Embeddings OpenAI + Chroma | `src/indexing/embeddings/`; `chromadb`; `OpenAIEmbeddingClient` | Recuperar similitud semantica | Representaciones vectoriales capturan proximidad conceptual | Complementa busqueda exacta | Coste/API externa; reindexacion al cambiar modelo o dimensiones | Aporta segunda via de recuperacion |
| Separacion de indice BM25 e indice vectorial | Carpetas `data/indexes/bm25` y `data/indexes/chroma` | Mantener mecanismos de retrieval independientes | Permite reconstruir o diagnosticar cada indice por separado | Reduce acoplamiento directo | Requiere sincronizar ambos con los mismos chunks | Base de la arquitectura hibrida |
| Retrieval hibrido | `HybridRetriever` en `src/retrieval/hybrid/retriever.py` | Combinar fortalezas lexicas y semanticas | Fusionar rankings puede aumentar cobertura sin elegir un unico retriever | Mayor flexibilidad | Mas parametros y posible latencia adicional | Determina que contexto llega al LLM |
| RRF | `src/retrieval/hybrid/rrf.py`; `HYBRID_RRF_K` | Fusionar rankings heterogeneos | RRF evita comparar directamente scores de naturaleza distinta | Simple y robusto para listas rankeadas | Requiere calibrar top-k y k | Afecta orden y presencia de chunks en contexto |
| Reranking BGE opcional | `src/retrieval/hybrid/reranker.py`; `RERANK_ENABLED` | Reordenar candidatos con modelo cruzado | Un reranker puede evaluar mejor la relacion query-fragmento que scores independientes | Potencial mejora de precision | Dependencia pesada de `FlagEmbedding`, `torch` y recursos locales | Aumenta coste/latencia del retrieval |
| Filtros por metadatos y seguridad | `src/retrieval/hybrid/filters.py`; campos `security_level_id`, `document_id`, `source_file` | Restringir candidatos segun condiciones | Los filtros permiten controlar el espacio de busqueda | Mayor trazabilidad y control | No equivalen a control de acceso completo | Necesarios para escenarios corporativos, pero insuficientes por si solos |
| Generacion con LLM local via Ollama | `src/generation/ollama/client.py`; `OLLAMA_BASE_URL` | Convertir evidencia recuperada en respuesta natural | Separar LLM local de APIs de extraccion/embedding reduce dependencia de proveedor en generacion | Control local del modelo generativo | Requiere Ollama operativo y modelo disponible | La respuesta depende del contexto y del prompt |
| Prompts externos | `prompts/page_extraction_prompt.txt`; `prompts/document_structure_prompt.txt`; prompts en generador | Centralizar instrucciones de LLM | Facilita revisar el comportamiento sin tocar logica de pipeline | Mejora mantenibilidad | Cambios de prompt pueden alterar salidas sin cambiar codigo | Requiere versionado y validacion tras cambios |
| Tests unitarios con fakes/mocks | `tests/test_*.py` | Validar contratos sin depender siempre de APIs externas | Permiten comprobar logica local y errores previsibles | Ejecucion mas controlada | No miden calidad real completa | Reducen riesgo de regresiones tecnicas |
| Diagnostico de retrieval | `src/retrieval/hybrid/diagnostics.py`; CLI `eval`, `compare`, `batch` | Medir retrieval contra datasets si existen | Hit@k y MRR son adecuados para validar recuperacion con relevancia conocida | Base para evaluacion futura | No hay dataset formal confirmado bajo `data/evaluation/` | La capacidad existe, pero falta evidencia experimental sistematica |

## 5. Decisiones por fase y dependencia entre componentes

### 5.1 Extraccion y limpieza

La extraccion y limpieza generan la representacion textual sobre la que opera todo el resto del sistema. La implementacion verificada produce `document_raw.md`, `document_limpio.md` y `document_metadata.json`. La extraccion usa OpenAI a partir de paginas PDF, mientras que la limpieza canonicaliza el documento mediante prompts externos.

La calidad de esta etapa condiciona directamente al chunking, a los indices y a la generacion. Si una tabla se extrae con ruido, si un codigo se pierde o si una seccion se reordena de forma incorrecta, las fases posteriores pueden funcionar tecnicamente pero sobre informacion degradada.

Los contratos principales que deben mantenerse son:

- Existencia de `document_limpio.md`.
- Existencia de `document_metadata.json`.
- Preservacion de identificadores, fuente, hash, paginas y nivel de seguridad.
- Separacion entre contenido textual y metadatos.

Cambios en la extraccion, la limpieza, los prompts o la estructura de metadatos obligan a reprocesar documentos y a regenerar chunks e indices. Si solo se modifica la generacion, estos artefactos no necesitan reconstruirse, pero si debe repetirse validacion end-to-end.

### 5.2 Chunking

Los chunks son la unidad de indexacion y retrieval. Esta decision es verificable en BM25, embeddings y retrieval, que consumen `chunks.json` en lugar de documentos completos. La justificacion tecnica razonada es que los documentos completos suelen ser demasiado extensos y heterogeneos para recuperacion precisa; dividirlos permite asociar consultas a fragmentos mas concretos y controlar el tamano del contexto enviado al LLM.

El chunking implementado usa una estrategia indicada como `semantic_hierarchical_hybrid`, con parametros de tokens objetivo, minimo, maximo y solapamiento. Los chunks incluyen contenido comun, contenido adaptado a embeddings y contenido adaptado a BM25. Esto permite optimizar parcialmente cada indice sin duplicar la logica de segmentacion.

La relacion entre tamano, contexto y coste es critica:

- Chunks demasiado pequenos pueden perder contexto.
- Chunks demasiado grandes pueden diluir la senal de ranking y aumentar coste de embeddings, almacenamiento y generacion.
- Solapamiento excesivo puede aumentar duplicados y coste.
- Solapamiento insuficiente puede cortar informacion necesaria.

Cambios de estrategia de chunking afectan a:

- IDs de chunks.
- Conteo de tokens y caracteres.
- Campos `content_for_embedding` y `content_for_bm25`.
- Indices BM25 y Chroma.
- Evaluacion de retrieval.
- Contexto de generacion.

### 5.3 Indice BM25

BM25 aporta recuperacion lexica. En documentacion corporativa, la busqueda exacta puede ser relevante para nombres de procedimientos, codigos, departamentos, acronimos, referencias normativas o expresiones muy especificas. Esta es una justificacion tecnica razonada, no una metrica empirica demostrada en el repositorio.

El indice BM25 depende de:

- La existencia de `chunks.json`.
- El campo `content_for_bm25`.
- La tokenizacion `spanish_simple_v1`.
- La preservacion de metadatos en los chunks.
- La persistencia del indice en `data/indexes/bm25/`.

Su limitacion principal es que no captura bien equivalencias semanticas si la consulta no comparte terminos con el fragmento. Tambien puede verse afectado por normalizacion, acentos, stopwords, morfologia, ruido de extraccion y variaciones terminologicas. Por ello, en esta arquitectura no opera como unico mecanismo de recuperacion.

### 5.4 Embeddings y base vectorial

Los embeddings complementan a BM25 mediante similitud semantica. La implementacion usa embeddings de OpenAI y persistencia local con Chroma. El campo principal de entrada es `content_for_embedding`, que incorpora informacion contextual del documento y la seccion.

La relacion entre modelo, dimension, coleccion e IDs es un contrato critico:

- El modelo por defecto en codigo es `text-embedding-3-large`.
- Las dimensiones configuradas por defecto son 3072.
- La coleccion por defecto es `rag_chunks_openai`.
- Los IDs de Chroma se derivan de `chunk_id`.

Mezclar embeddings generados con modelos o dimensiones distintos dentro de una misma coleccion puede invalidar la comparabilidad de vectores. Cambiar el modelo, la dimension, el texto de entrada o los IDs requiere reconstruir la coleccion vectorial. La dependencia de OpenAI implica coste, credenciales y disponibilidad de API durante la indexacion.

### 5.5 Retrieval hibrido

El retrieval hibrido combina BM25 y embeddings. La implementacion permite ejecutar ambos, aplicar filtros, fusionar rankings con RRF y aplicar reranking local si esta habilitado. Esta decision puede ser adecuada porque BM25 y embeddings cometen errores distintos: uno depende mas de coincidencia lexica y el otro de proximidad semantica.

Los filtros disponibles permiten restringir por metadatos como `document_id`, `source_file`, `security_level_id` y `chunking_version`. La fusion RRF evita comparar directamente scores que no son homogeneos. El reranking BGE reevalua candidatos mediante un modelo cruzado local.

Los compromisos son:

- Mayor cobertura potencial frente a un unico retriever.
- Mayor complejidad de configuracion.
- Mayor latencia por ejecutar dos recuperadores y, si procede, reranker.
- Necesidad de mantener sincronizados dos indices.
- Riesgo de que filtros o top-k mal configurados excluyan evidencia relevante.

El retrieval tiene impacto directo sobre el contexto final. La generacion solo puede responder con base en los fragmentos seleccionados; por tanto, fallos de recuperacion se trasladan a la respuesta.

### 5.6 Generacion

La generacion esta separada del retrieval. Esta separacion es una decision verificable porque `src/generation/ollama/` consume resultados recuperados y no accede a PDFs ni a `document_raw.md`. La justificacion tecnica razonada es que aislar la generacion permite inspeccionar y evaluar el contexto antes de invocar al LLM.

El contexto se construye en `context.py` con evidencias etiquetadas como fuentes. El generador exige una pregunta no vacia y puede devolver un mensaje de contexto insuficiente si no hay suficientes fuentes. El prompt del sistema instruye al modelo para contestar en espanol y fundamentarse en el contexto.

Las limitaciones de grounding siguen presentes:

- Si el contexto recuperado es irrelevante, el LLM puede producir una respuesta incompleta o incorrecta.
- El sistema no verifica automaticamente cada afirmacion contra una fuente.
- La calidad depende del prompt y del modelo local disponible en Ollama.
- La ventana de contexto y los limites de caracteres obligan a truncar o excluir fragmentos.

### 5.7 Validacion y evaluacion

Existe validacion tecnica mediante tests unitarios en `tests/`. Estos tests cubren procesado, limpieza, validacion, metadatos, chunking, BM25, embeddings, retrieval hibrido y generacion con Ollama, en muchos casos usando fakes o mocks para evitar dependencias externas.

Tambien existe infraestructura de diagnostico para retrieval en `src/retrieval/hybrid/diagnostics.py`, con metricas como hit@k y MRR cuando se proporciona un dataset de evaluacion. Sin embargo, no se confirma en el repositorio un dataset estable bajo `data/evaluation/`. Existe `preguntas.txt`, pero su presencia no equivale por si sola a un conjunto evaluativo con ground truth.

Por tanto:

- La validacion tecnica de contratos esta parcialmente cubierta.
- La evaluacion sistematica de calidad de retrieval esta preparada, pero no demostrada con un dataset formal versionado.
- La evaluacion end-to-end de respuestas generadas requiere revision adicional.
- No hay evidencia de analisis estadistico, nDCG, evaluacion humana formal, pruebas de seguridad o pruebas de carga.

## 6. Contratos de datos y compatibilidad entre fases

Los contratos de datos son el mecanismo que permite que las fases sean modulares sin quedar desconectadas. La tabla siguiente resume los artefactos reales mas relevantes.

| Artefacto | Productor | Consumidor | Campos o propiedades criticas | Riesgo si cambia | Accion necesaria |
| --- | --- | --- | --- | --- | --- |
| `document_raw.md` | Extraccion en `src/extraccion_limpieza/processor.py` | Limpieza y auditoria | Texto extraido por paginas/documento | Limpieza recibe contenido distinto o incompleto | Repetir limpieza y revisar calidad |
| `document_limpio.md` | Limpieza OpenAI | Chunking | Markdown limpio, encabezados, contenido canonicalizado | Chunking incorrecto o perdida de estructura | Regenerar chunks e indices |
| `document_metadata.json` | Metadatos de extraccion/limpieza | Chunking, trazabilidad | `document_id`, `source_file`, hash, paginas, seguridad | Chunks pierden trazabilidad o filtros fallan | Actualizar consumidores y regenerar chunks |
| `document_registry.json` | Procesador documental | Procesador documental | Hashes y relacion de documentos procesados | Duplicados o saltos incorrectos | Revisar registro antes de reprocesar |
| `chunks.json` | `src/chunking/chunker.py` | BM25, embeddings, retrieval indirecto | Lista de chunks, version, campos de contenido y metadatos | Indices incompatibles o incompletos | Reconstruir BM25 y embeddings |
| `chunk_id` | Chunking | BM25, Chroma, RRF, trazabilidad | Identificador unico por chunk | Deduplicacion y correspondencia entre indices fallan | Reindexar ambos indices y revisar resultados |
| `content` | Chunking | Retrieval, generacion | Texto visible del chunk | Respuestas pierden evidencia o contienen ruido | Regenerar indices si cambia el texto base |
| `content_for_bm25` | Chunking | BM25 | Texto optimizado para busqueda lexica | Ranking lexico cambia o se degrada | Reconstruir indice BM25 |
| `content_for_embedding` | Chunking | Embeddings | Texto enviado al modelo de embeddings | Vectores dejan de representar la version actual | Reconstruir coleccion vectorial |
| Indice BM25 | `BM25Indexer` | `BM25Retriever`, `HybridRetriever` | `bm25_index.pkl`, `bm25_chunks.json`, config y stats | Retrieval lexico desactualizado | Reindexar BM25 |
| Coleccion Chroma | `EmbeddingIndexer` | `VectorRetriever`, `HybridRetriever` | IDs, vectores, metadatos, modelo, dimensiones | Retrieval semantico inconsistente | Recrear o reemplazar coleccion |
| Resultado de retrieval | BM25, vectorial, RRF, reranker | Generacion, diagnostico, CLI | `chunk_id`, `content`, `score`, `rank`, `retriever`, `metadata`, campos de fusion/rerank | Contexto incompleto o salida incompatible | Actualizar formateadores, generador y tests |
| Contexto evidencial | `build_evidence_context` | Generador Ollama | Fuentes etiquetadas, contenido truncado, metadatos | El LLM recibe evidencia insuficiente o mal citada | Revisar prompt y generacion |
| Respuesta final | `RagAnswerGenerator` y formatters | Usuario/CLI | Respuesta, fuentes, metadatos de retrieval/generacion | Perdida de trazabilidad | Ajustar formato y tests |
| Estadisticas de indices | Builders BM25/embeddings | Auditoria y documentacion | Configuracion, conteos, tiempos, modelo | Dificil reproducir estado del indice | Regenerar stats junto al indice |

Cambios que obligan a regenerar artefactos:

- **Regenerar chunks**: cambios en `document_limpio.md`, `document_metadata.json`, estrategia de chunking, campos de metadatos o reglas de contenido.
- **Reconstruir BM25**: cambios en `chunks.json`, `content_for_bm25`, tokenizacion, normalizacion, filtros de indexacion o version de chunking.
- **Reconstruir embeddings**: cambios en `content_for_embedding`, modelo, dimensiones, batch de indexacion, IDs o coleccion.
- **Recrear coleccion vectorial**: cambios de modelo/dimension, corrupcion de Chroma, sustitucion de corpus o modificacion incompatible de IDs.
- **Revisar filtros**: cambios en campos de metadatos, niveles de seguridad, nombres de documentos o version de chunking.
- **Revisar prompts**: cambios en extraccion, limpieza o generacion que afecten al contenido resultante.
- **Volver a ejecutar pruebas**: cambios en cualquier contrato de entrada/salida, ranking, formato de respuesta o configuracion por defecto.

## 7. Reproducibilidad, configuracion y gestion de artefactos

La arquitectura favorece parcialmente la reproducibilidad mediante configuracion externa, comandos CLI, artefactos persistentes e indices locales. Los mecanismos verificables son:

- `.env.example` con variables de rutas, modelos, modos de extraccion, parametros de retrieval, reranking y Ollama.
- `requirements.txt` con dependencias Python, incluyendo OpenAI, PyMuPDF, Chroma, rank-bm25, FlagEmbedding y torch.
- `src/config.py` para carga central de configuracion de extraccion y rutas principales.
- Configuraciones especificas en modulos BM25, embeddings, retrieval hibrido y Ollama.
- CLI para ejecutar fases completas o parciales.
- Hash SHA-256 de documentos fuente.
- Artefactos persistentes bajo `outputs/`.
- Indices persistentes bajo `data/indexes/bm25/` y `data/indexes/chroma/`.
- Archivos de estadisticas como `bm25_stats.json` y `embedding_index_stats.json`.
- Tests unitarios para contratos funcionales.

La reproducibilidad no es absoluta. El sistema depende de servicios externos para extraccion, limpieza y embeddings, y de modelos locales para reranking y generacion. Si un proveedor cambia el comportamiento de un modelo o si se modifica un prompt, el contenido resultante puede variar aunque el codigo sea el mismo.

### Riesgos de reproducibilidad

| Riesgo | Evidencia disponible | Impacto potencial | Mitigacion actual | Estado |
| --- | --- | --- | --- | --- |
| Dependencia de API externa OpenAI | `OpenAIExtractionClient`, `OpenAIEmbeddingClient`, `OPENAI_API_KEY` | Variaciones de salida, coste, disponibilidad | Reintentos, timeouts, configuracion externa | Limitacion verificable |
| Cambios de version de modelos | Modelos configurables en `.env.example` y configs | Artefactos no comparables entre ejecuciones | Persistencia de stats/configs de indices | Requiere control operativo |
| Cambios en prompts | Prompts externos en `prompts/` | Diferencias en limpieza/extraccion | Prompts versionables como archivos | Requiere validacion tras cambios |
| Indices obsoletos | Indices persistentes separados de outputs | Retrieval sobre chunks antiguos | Comandos de reconstruccion | Requiere disciplina manual |
| Artefactos no versionados o generados localmente | `outputs/`, `data/indexes/` | Dificultad de reproducir estado exacto en otro entorno | Stats y configs persistidos | Pendiente de estrategia formal |
| Falta de semillas globales | No se observa control de semillas para LLM/API | Resultados no deterministas en fases generativas | Temperatura baja en Ollama | Limitacion verificable |
| Dependencias del entorno | `torch==2.11.0+cu128`, FlagEmbedding, Ollama | Diferencias CPU/GPU o instalacion | `requirements.txt` | Requiere documentacion operacional |
| Rutas locales | Defaults `PDFs`, `outputs`, `data/indexes` | Problemas si cambia estructura de proyecto | Configuracion por `.env` | Riesgo moderado |
| Diferencias CPU/GPU | Reranker `device=auto`, `RERANKER_USE_FP16` | Latencia y compatibilidad variables | Fallback parcial fp32 en reranker | Requiere pruebas por entorno |

Un aspecto pendiente de confirmar es la politica formal de versionado de artefactos generados. El repositorio contiene outputs e indices, pero no se observa un mecanismo completo de manifest o snapshot que relacione de forma inmutable corpus, prompts, configuracion, modelos e indices.

## 8. Seguridad, privacidad y gestion de informacion sensible

Los mecanismos verificables de seguridad y privacidad son limitados y deben describirse con precision.

### Mecanismos existentes

| Mecanismo | Evidencia | Alcance real |
| --- | --- | --- |
| Niveles de seguridad documental | `src/extraccion_limpieza/security.py`; campos `security_level` y `security_level_id` en chunks | Clasificacion como metadato; permite filtrado posterior |
| Filtros por seguridad | `src/retrieval/hybrid/filters.py`; parametro `max_security_level` | Exclusion de resultados por nivel en retrieval |
| Manejo de secretos mediante entorno | `.env.example`; `OPENAI_API_KEY`; `src/config.py` | La clave no debe estar en codigo; se carga desde entorno |
| Separacion de artefactos | `outputs/`, `data/indexes/` | Facilita localizar datos procesados e indices |
| Validacion de entrada documental | `validation.py`; comprobaciones de paginas extraidas/fallidas | Reduce procesado de extracciones claramente invalidas |
| Uso local de Ollama para generacion | `OLLAMA_BASE_URL=http://localhost:11434`; cliente HTTP local por defecto | La generacion puede ejecutarse localmente si Ollama esta disponible |

### Distinciones importantes

El campo `security_level` es un metadato de seguridad, no un sistema completo de autorizacion. El filtro `max_security_level` puede limitar resultados segun metadatos, pero no equivale a autenticacion de usuarios, gestion de roles, auditoria de accesos ni enforcement externo.

No se observa implementacion verificada de:

- Control de acceso por usuario.
- Autenticacion o autorizacion.
- Anonimizacion automatica.
- Redaccion de informacion sensible.
- Clasificacion automatica de datos personales.
- Proteccion formal frente a prompt injection.
- Politica de retencion o borrado.
- Pruebas especificas de seguridad.
- Cumplimiento normativo RGPD, ISO, ENS u otros marcos.

### Riesgos y limitaciones de seguridad

| Riesgo o limitacion | Evidencia o razon tecnica | Impacto potencial | Recomendacion futura |
| --- | --- | --- | --- |
| Envio de contenido a servicios externos | Extraccion, limpieza y embeddings usan OpenAI | Exposicion de contenido documental a un proveedor externo | Definir politica de datos, revisar terminos de tratamiento y valorar modelos locales si aplica |
| Filtrado de seguridad no equivalente a permisos | Solo se observan metadatos y filtros | Un uso incorrecto de la CLI podria recuperar contenido no autorizado | Incorporar capa de autorizacion si se despliega para usuarios |
| Ausencia de redaccion automatica | No hay modulo de anonimizacion/redaccion | Datos sensibles pueden entrar en prompts, indices o logs | Introducir deteccion y mascarado cuando el dominio lo requiera |
| Logs y salidas CLI pueden contener contenido | Los comandos muestran resultados y respuestas | Posible exposicion en terminales o ficheros de salida | Establecer niveles de logging y formatos seguros |
| Prompt injection documental | No se observa defensa especifica | Instrucciones contenidas en documentos podrian afectar al LLM si llegan al contexto | Separar instrucciones del sistema y contenido, y anadir validaciones de contexto |
| Dependencia de credenciales | `OPENAI_API_KEY` necesaria para fases externas | Fallos operativos o exposicion accidental si se gestiona mal | Uso de gestores de secretos en entornos productivos |
| Falta de pruebas de seguridad | No hay tests dedicados | Riesgos no cuantificados | Incorporar casos de abuso, permisos y leakage |

No se debe afirmar que el sistema cumple normativas de privacidad o seguridad sin evidencias adicionales. En su estado actual, la seguridad esta representada principalmente como metadato y filtro de retrieval.

## 9. Rendimiento, escalabilidad y coste

El rendimiento y coste del sistema dependen de varias fases. El repositorio contiene configuraciones, artefactos de indices y dependencias que permiten razonar sobre impactos potenciales, pero no contiene una evaluacion formal de latencia, coste economico ni escalabilidad bajo carga.

| Factor | Componente afectado | Impacto potencial | Evidencia disponible | Limitacion de la evidencia | Recomendacion |
| --- | --- | --- | --- | --- | --- |
| Extraccion con OpenAI | Extraccion y limpieza | Coste por documento y dependencia de red/API | `OpenAIExtractionClient`, `.env.example`, reintentos/timeouts | No hay costes ni tiempos agregados formales | Registrar tiempo y coste por documento |
| Limpieza con LLM | Limpieza documental | Variabilidad, coste y posible cuello de botella | Prompts externos y limites de caracteres | No hay evaluacion sistematica de calidad de limpieza | Validar muestras y preservar diffs entre raw/limpio |
| Numero de chunks | BM25, embeddings, retrieval, generacion | Afecta almacenamiento, latencia y coste de embeddings | Stats de indices existentes y `chunks.json` | Las cifras son estado local, no capacidad maxima | Monitorizar conteos por corpus y version |
| Embeddings OpenAI | Indexacion vectorial | Coste por chunk y dependencia externa | `OpenAIEmbeddingClient`; modelo/dimensiones configurados | No hay coste monetario registrado | Guardar modelo, dimension y fecha de indexacion |
| Persistencia Chroma | Retrieval vectorial | Escalabilidad local limitada por almacenamiento/recursos | `data/indexes/chroma/`; `chromadb` | No hay pruebas de corpus grande | Medir latencia por tamano de coleccion |
| BM25 local | Retrieval lexico | Indexacion y busqueda en memoria/disco local | `rank-bm25`, `bm25_index.pkl` | No hay pruebas de carga | Medir tiempos de carga y consulta |
| RRF | Retrieval hibrido | Coste bajo de fusion sobre listas top-k | `rrf.py`; top-k configurables | No se mide impacto aislado | Mantener top-k razonables y evaluados |
| Reranking BGE | Retrieval hibrido | Aumenta latencia y uso CPU/GPU | `FlagEmbedding`, `torch`, `RERANK_CANDIDATE_K`, `RERANK_TOP_K` | No hay benchmark formal | Medir con y sin reranking |
| Generacion Ollama | Respuesta final | Latencia dependiente de modelo local, hardware y contexto | `OllamaClient`, `OLLAMA_NUM_CTX`, `RAG_MAX_CONTEXT_CHARS` | No hay tiempos por respuesta versionados | Registrar latencia y longitud de contexto |
| Ejecucion por lotes | CLI y pipeline | Permite procesar corpus completo, pero puede acumular coste | `process-all`, `chunk-all`, index-dir, batch | No hay planificador ni control de cuotas | Anadir logs/resumen operativo por lote |
| Reindexacion | BM25 y embeddings | Puede ser costosa si se regenera todo | Comandos de indexacion separados | No hay indexacion incremental confirmada | Evaluar reconstruccion incremental o manifests |

Comportamientos medidos en el proyecto solo deben inferirse de artefactos de estadisticas existentes, como `bm25_stats.json` o `embedding_index_stats.json`, si se citan en un analisis concreto. Para una memoria academica, estos datos deben tratarse como evidencia local de una ejecucion, no como benchmark general del sistema.

## 10. Limitaciones actuales del sistema

Esta seccion resume limitaciones verificables. La prioridad indicada es una recomendacion tecnica para evolucion del proyecto, no una medida empirica.

### 10.1 Limitaciones de datos y preprocesamiento

| Limitacion | Evidencia o razon tecnica | Impacto potencial | Prioridad | Mitigacion actual | Recomendacion futura |
| --- | --- | --- | --- | --- | --- |
| Ingestion centrada en PDF | CLI y procesador orientados a PDFs; no se confirma ingestion no-PDF | Corpus en otros formatos queda fuera | Media | Entrada configurable por carpeta PDF | Incorporar conectores para DOCX, HTML u otros formatos si el alcance lo requiere |
| Dependencia de calidad de extraccion | El pipeline parte de `document_raw.md` generado por LLM/API | Errores iniciales se propagan | Alta | Validacion de paginas y limpieza posterior | Crear muestreos de calidad y tests con PDFs representativos |
| Tablas, imagenes y layout complejo | Markdown puede simplificar estructuras visuales | Perdida de relaciones tabulares o visuales | Alta | Prompt de extraccion intenta preservar contenido | Evaluar extraccion especializada de tablas e imagenes |
| Ausencia de OCR local especifico confirmado | No se observa modulo OCR independiente | PDFs escaneados pueden depender de capacidades externas | Media | Extraccion mediante renderizado/API | Documentar cobertura real de PDFs escaneados |
| Reparacion general de mojibake no confirmada | Documentacion previa menciona mojibake en artefactos existentes; no hay fase general de reparacion | Texto corrupto puede afectar retrieval | Media | Limpieza OpenAI en procesado | Anadir validadores de encoding y normalizacion |

### 10.2 Limitaciones de chunking e indexacion

| Limitacion | Evidencia o razon tecnica | Impacto potencial | Prioridad | Mitigacion actual | Recomendacion futura |
| --- | --- | --- | --- | --- | --- |
| Parametros heuristicos de chunking | Valores objetivo/min/max/overlap en `chunker.py` | Granularidad suboptima para algunos documentos | Alta | Preservacion de secciones y solapamiento | Evaluar parametros con dataset de retrieval |
| Falta de parent-child retrieval confirmada | No se observa indice jerarquico padre-hijo | Puede faltar contexto documental amplio | Media | `section_path` y prefijos contextuales | Implementar recuperacion jerarquica si mejora evaluacion |
| Reindexacion necesaria tras cambios | BM25 y Chroma dependen de `chunks.json` | Coste operativo y riesgo de indices obsoletos | Alta | CLIs separadas de indexacion | Crear manifest de versionado de chunks e indices |
| Duplicados o solapamientos | El solapamiento es parte de la estrategia | Resultados redundantes | Media | RRF deduplica por `chunk_id` entre retrievers | Deduplicar semanticamente contexto antes de generar |
| Sensibilidad a campos especificos | BM25 usa `content_for_bm25`; embeddings usan `content_for_embedding` | Cambios de campo rompen indices | Alta | Validaciones de carga de chunks | Tests de compatibilidad de schema |

### 10.3 Limitaciones de retrieval

| Limitacion | Evidencia o razon tecnica | Impacto potencial | Prioridad | Mitigacion actual | Recomendacion futura |
| --- | --- | --- | --- | --- | --- |
| Falta de dataset formal confirmado | No se confirma `data/evaluation/` versionado | No se puede demostrar calidad global | Alta | Infraestructura de diagnostico hit@k/MRR | Construir dataset con preguntas, documentos y chunks relevantes |
| Parametros top-k y RRF no calibrados empiricamente | Configurables en `.env.example`; no hay estudio formal | Ranking suboptimo | Alta | Valores por defecto razonables | Optimizar con evaluacion reproducible |
| Dependencia de dos indices sincronizados | Hybrid necesita BM25 y Chroma compatibles | Resultados incoherentes si uno queda obsoleto | Alta | Stats/configs de indices | Manifest que verifique corpus, hash y version |
| Explicabilidad limitada del ranking final | RRF y reranking guardan metadatos, pero no explican semanticamente cada decision | Dificil justificar por que un chunk quedo arriba | Media | Campos `fusion`, ranks y scores | Reportes de diagnostico por consulta |
| Filtros potencialmente restrictivos | `filters.py` aplica condiciones de inclusion | Evidencia relevante puede quedar fuera | Media | Filtros configurables | Tests con filtros y casos limite |

### 10.4 Limitaciones de generacion

| Limitacion | Evidencia o razon tecnica | Impacto potencial | Prioridad | Mitigacion actual | Recomendacion futura |
| --- | --- | --- | --- | --- | --- |
| Dependencia del contexto recuperado | Generacion consume evidencias del retrieval | Si retrieval falla, respuesta falla | Alta | Mensaje de contexto insuficiente si hay pocas fuentes | Evaluar retrieval antes de generacion |
| Riesgo de alucinacion | Cualquier LLM puede generar texto no soportado si el contexto es ambiguo | Respuestas incorrectas | Alta | Prompt exige basarse en contexto y citar fuentes | Verificacion automatica de citas/afirmaciones |
| Sin citas por afirmacion verificadas automaticamente | Formatter incluye fuentes, pero no se observa comprobacion afirmacion-fuente | Trazabilidad parcial | Media | Fuentes etiquetadas en contexto | Evaluador de grounding |
| Limites de ventana/contexto | `RAG_MAX_CONTEXT_CHARS`, `RAG_MAX_CHUNK_CHARS`, `num_ctx` | Exclusion o truncado de evidencia | Media | Truncado controlado y recuento de omitidos | Seleccion de contexto mas estructurada |
| Dependencia de Ollama local | Cliente HTTP a servidor local | Fallos si el servicio/modelo no esta disponible | Media | Errores especificos del cliente | Checks operativos previos |

### 10.5 Limitaciones operativas

| Limitacion | Evidencia o razon tecnica | Impacto potencial | Prioridad | Mitigacion actual | Recomendacion futura |
| --- | --- | --- | --- | --- | --- |
| No se observa despliegue productivo | CLI local, sin API web funcional confirmada | Uso limitado a entorno tecnico | Media | CLI reproducible | Definir API o interfaz si se requiere uso final |
| Sin CI/CD confirmado | No se observa configuracion de pipeline de integracion | Regresiones no detectadas automaticamente | Media | Tests unittest locales | Anadir CI con compile y tests |
| Observabilidad limitada | Logs y stats, pero sin monitorizacion central | Dificil analizar fallos en produccion | Media | Logging y archivos de estadisticas | Metricas estructuradas por fase |
| Gestion manual de credenciales | `.env` y variables de entorno | Riesgo operativo | Alta en produccion | `.env.example` sin secretos | Gestor de secretos y politicas de rotacion |
| Dependencias pesadas de entorno | torch CUDA, FlagEmbedding, Ollama | Instalacion y portabilidad complejas | Media | `requirements.txt` | Documentar perfiles CPU/GPU |

### 10.6 Limitaciones de evaluacion

| Limitacion | Evidencia o razon tecnica | Impacto potencial | Prioridad | Mitigacion actual | Recomendacion futura |
| --- | --- | --- | --- | --- | --- |
| Evaluacion de calidad no formalizada | Infraestructura existe, dataset no confirmado | No se puede afirmar precision global | Alta | `diagnostics.py` con hit@k/MRR | Crear benchmark interno versionado |
| Falta de metricas avanzadas | No se observa nDCG, MAP ni evaluacion de grounding | Vision incompleta del rendimiento | Media | Hit@k y MRR | Incorporar metricas segun necesidad |
| Pruebas unitarias no sustituyen evaluacion | Tests usan fakes/mocks | Contratos pasan, pero calidad real no queda demostrada | Alta | Cobertura por modulos principales | Tests end-to-end con corpus reducido |
| Sin analisis estadistico | No hay comparativas con significancia | Dificil defender mejoras | Baja/media | Comparacion CLI posible | Disenar experimentos reproducibles |
| Sin pruebas especificas de seguridad | No se observan tests de prompt injection/permisos | Riesgos no cuantificados | Media | Metadatos y filtros | Casos de abuso y leakage |

## 11. Riesgos de mantenimiento y evolucion

El principal riesgo de evolucion es modificar un componente sin actualizar los contratos que consumen las fases posteriores. La arquitectura modular facilita el mantenimiento, pero solo si los artefactos compartidos se tratan como interfaces estables.

| Cambio propuesto | Componentes afectados | Riesgo principal | Artefactos a regenerar | Pruebas recomendadas |
| --- | --- | --- | --- | --- |
| Cambiar formato de `document_limpio.md` | Chunking, BM25, embeddings, generacion indirecta | Segmentacion incorrecta o perdida de estructura | `chunks.json`, BM25, Chroma | `test_chunking.py`, retrieval end-to-end |
| Cambiar schema de `document_metadata.json` | Chunking, filtros, trazabilidad | Campos ausentes o incompatibles | `chunks.json`, indices si campos pasan a metadatos | Tests de metadata, chunking y filtros |
| Cambiar formato de `chunks.json` | BM25, embeddings, retrieval | Fallo de indexacion o perdida de campos | BM25 y Chroma | Tests BM25, embeddings, hybrid |
| Cambiar `chunk_id` | Chroma, BM25, RRF, trazabilidad | Deduplicacion y correspondencia rotas | Ambos indices | Tests de fusion y recuperacion |
| Cambiar modelo de embeddings | Chroma, retrieval vectorial | Vectores incompatibles | Coleccion Chroma completa | Tests de indexacion y busqueda vectorial |
| Cambiar dimensiones de embeddings | Chroma | Error de insercion o consulta | Coleccion Chroma | Tests de embeddings |
| Modificar tokenizacion BM25 | BM25 | Rankings no comparables | Indice BM25 | Tests BM25 y evaluacion retrieval |
| Cambiar niveles de seguridad | Chunking, filtros, retrieval | Filtrado incorrecto | Chunks e indices si se persiste el cambio | Tests de security/filter |
| Modificar rutas por defecto | CLI, configs, documentacion | Comandos rotos o artefactos no encontrados | No siempre aplica | Tests CLI/manuales |
| Regenerar parcialmente el corpus | BM25, Chroma, retrieval | Indices mezclan versiones distintas | Indices afectados | Comparar stats, conteos y hashes |
| Cambiar prompts de extraccion/limpieza | Outputs, chunks, indices | Diferencias de contenido no controladas | Outputs, chunks, indices | Muestreo manual y tests end-to-end |
| Cambiar prompt de generacion | Respuestas | Variacion de formato o grounding | No requiere indices | Tests de generacion y revision cualitativa |
| Actualizar dependencias | Todas | Cambios de API o comportamiento | Segun componente | `compileall`, `unittest`, pruebas manuales |
| Cambiar proveedor de LLM/embeddings | Extraccion, limpieza, embeddings o generacion | Incompatibilidad de API, modelo o formato | Segun fase | Tests con fakes y prueba real controlada |
| Modificar filtros | Retrieval, generacion | Evidencia relevante excluida o exceso de resultados | No necesariamente | Tests con filtros y dataset de evaluacion |
| Cambiar estructura de resultados | CLI, generacion, formatters | Consumidores no compatibles | No necesariamente | Tests de formatter/generator/CLI |

## 12. Alternativas consideradas y comparacion tecnica

Esta seccion no afirma que las alternativas hayan sido evaluadas empiricamente. Clasifica su estado segun evidencia en codigo, configuracion o documentacion.

| Alternativa | Estado en el proyecto | Ventajas potenciales | Inconvenientes potenciales | Evidencia disponible | Conclusion prudente |
| --- | --- | --- | --- | --- | --- |
| BM25 como unico retrieval | No implementada como estrategia final, aunque BM25 existe | Simple, local, interpretable | Limitada ante consultas semanticas | BM25 indexer/retriever y CLI | Util como componente, no como unica via segun arquitectura actual |
| Recuperacion exclusivamente vectorial | No implementada como estrategia final, aunque vectorial existe | Captura similitud conceptual | Puede fallar en terminos exactos; coste de embeddings | Chroma/OpenAI retriever | Util como componente, no suficiente como decision global verificada |
| Retrieval hibrido BM25 + embeddings | Implementada | Combina senales lexicas y semanticas | Mayor complejidad y sincronizacion | `HybridRetriever`, RRF, configs | Es la estrategia real del sistema |
| RRF frente a combinacion ponderada de scores | RRF implementado; ponderacion no observada como fusion principal | Evita normalizar scores heterogeneos | Menor control fino que pesos calibrados | `rrf.py` | Decision razonable para fusion de rankings heterogeneos |
| Reranking frente a no reranking | Reranking implementado como opcional | Puede mejorar orden de candidatos | Latencia y dependencia de modelo local | `reranker.py`, `RERANK_ENABLED` | Adecuado si se valida su coste/beneficio |
| OpenAI embeddings frente a embeddings locales | OpenAI implementado; locales no implementados para embeddings principales | Calidad gestionada por proveedor, API simple | Coste, privacidad, dependencia externa | `OpenAIEmbeddingClient` | Cambio a local seria recomendacion futura, no funcionalidad actual |
| Chroma frente a otra base vectorial | Chroma implementado; alternativas no evaluadas | Persistencia local y simplicidad | Escalabilidad productiva no demostrada | `chromadb`, `data/indexes/chroma` | Suficiente para entorno local/prototipo; produccion requeriria evaluacion |
| Chunking jerarquico frente a segmentacion fija | Estrategia declarada como semantica/jerarquica/hibrida | Preserva secciones y contexto | Mas compleja que split fijo | `CHUNKING_STRATEGY`, `section_path` | Decision implementada; falta evaluacion comparativa formal |
| Persistencia local frente a servicio gestionado | Persistencia local implementada | Control local, menor complejidad inicial | Menos capacidades operativas gestionadas | `outputs/`, `data/indexes/` | Coherente con TFG/prototipo; produccion podria requerir servicio |
| LLM local via Ollama frente a LLM externo para generacion | Ollama implementado para generacion; OpenAI usado en extraccion/limpieza/embeddings | Control local de generacion | Requiere hardware/modelo local | `src/generation/ollama/` | Decision implementada para respuesta final; no elimina dependencias externas del pipeline |
| Dataset formal de evaluacion | Recomendacion futura; infraestructura parcial | Permite medir calidad y comparar cambios | Requiere etiquetado y mantenimiento | `diagnostics.py`; ausencia de `data/evaluation/` confirmada en analisis | Prioritario para defender resultados tecnicos |
| Framework de agentes | No evaluado/no implementado funcionalmente | Podria automatizar tareas complejas | Mayor complejidad y riesgo | AGENTS.md indica que no hay `src/agents/` funcional | No forma parte del sistema actual |

## 13. Hoja de ruta de evolucion priorizada

Las mejoras siguientes son recomendaciones futuras basadas en limitaciones observables. No deben presentarse como funcionalidades existentes.

### 13.1 Mejoras prioritarias de corto plazo

| Mejora | Problema que resuelve | Componentes afectados | Beneficio esperado | Coste o riesgo | Prioridad | Dependencias previas | Criterio de validacion | Resultado verificable esperado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Crear dataset formal de evaluacion de retrieval | Falta de evidencia empirica | `data/evaluation/`, diagnostics, CLI | Medir hit@k/MRR de forma reproducible | Requiere etiquetado | Alta | Definir formato y ground truth | `python -m src.retrieval.hybrid.cli eval` ejecuta sobre dataset versionado | Reporte con metricas y consultas trazables |
| Manifest de versionado de artefactos | Riesgo de indices obsoletos | outputs, BM25, Chroma | Relacionar corpus, chunks, prompts, modelos e indices | Trabajo de integracion | Alta | Identificar campos minimos | Validacion que detecte mismatch | Error claro cuando indice no coincide con chunks |
| Sincronizar `.env.example`, README y defaults de codigo | Discrepancias de configuracion | Configuracion y documentacion | Menos ambiguedad operativa | Bajo | Revisar variables reales | Comparacion manual o test de docs/config | Documentacion y ejemplo coherentes |
| Tests end-to-end con corpus minimo | Tests unitarios no prueban flujo completo | CLI, pipeline, indices, generation fake | Detectar regresiones de contrato | Puede requerir fixtures | Alta | Corpus de prueba pequeno | Test reproduce flujo sin APIs reales | Pipeline minimo validado |
| Reporte de diagnostico por consulta | Explicabilidad limitada | Retrieval, formatter, CLI | Ver ranks BM25/vector/RRF/rerank | Bajo/medio | Campos ya existen | Salida incluye trazas por consulta | Diagnostico legible y comparable |

### 13.2 Mejoras de medio plazo

| Mejora | Problema que resuelve | Componentes afectados | Beneficio esperado | Coste o riesgo | Prioridad | Dependencias previas | Criterio de validacion | Resultado verificable esperado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Calibrar parametros de retrieval | Top-k, RRF y reranking no evaluados formalmente | Hybrid retrieval | Mejor seleccion de contexto | Requiere dataset | Alta | Dataset formal | Comparacion reproducible entre configuraciones | Configuracion recomendada justificada por metricas |
| Evaluar impacto del reranking | Coste/beneficio no medido | Reranker, retrieval | Decidir cuando activarlo | Requiere benchmark | Media | Dataset y medicion de latencia | Comparar con/sin reranker | Tabla de calidad y tiempo |
| Mejorar seleccion de contexto | Truncado puede excluir evidencia | Context builder, generator | Contexto mas compacto y relevante | Riesgo de perder informacion | Media | Diagnostico de fuentes | Tests de grounding y revision manual | Menos fuentes omitidas para misma pregunta |
| Validacion de encoding y calidad textual | Mojibake/ruido afecta retrieval | Extraccion, limpieza, chunking | Detectar documentos problematicos | Reglas pueden dar falsos positivos | Media | Criterios de calidad | Reporte por documento | Lista de advertencias accionables |
| Observabilidad por fase | Falta de metricas operativas | CLI, logs, stats | Medir tiempos, conteos y errores | Instrumentacion adicional | Media | Definir schema de logs | Ejecucion produce resumen estructurado | Comparacion entre ejecuciones |

### 13.3 Mejoras de largo plazo

| Mejora | Problema que resuelve | Componentes afectados | Beneficio esperado | Coste o riesgo | Prioridad | Dependencias previas | Criterio de validacion | Resultado verificable esperado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Control de acceso real | Metadatos de seguridad no son autorizacion | Retrieval, interfaz, usuarios | Evitar acceso indebido | Alto | Modelo de usuarios/roles | Tests de permisos | Consultas devuelven solo contenido autorizado |
| Redaccion/anonimizacion de datos sensibles | Contenido puede enviarse a APIs/indices | Extraccion, limpieza, embeddings | Reducir exposicion de datos | Alto | Politica de datos | Tests con patrones sensibles | Datos sensibles mascarados segun reglas |
| Interfaz de usuario o API | CLI limita uso final | Retrieval, generacion, auth | Facilitar adopcion | Medio/alto | Seguridad y observabilidad | Pruebas de integracion | Endpoint o UI con trazabilidad |
| Indexacion incremental | Reindexacion completa puede ser costosa | Chunking, BM25, Chroma | Actualizar corpus de forma eficiente | Complejidad de consistencia | Media | Manifest de artefactos | Alta/baja/modificacion detectadas | Solo documentos modificados reindexados |
| Evaluacion de grounding de respuestas | Respuestas no se verifican automaticamente | Generacion, evaluacion | Medir fidelidad al contexto | Requiere criterios | Media | Dataset y fuentes esperadas | Evaluador marca afirmaciones no soportadas | Reporte de groundedness |
| Despliegue reproducible | Entorno local complejo | Dependencias, Ollama, Chroma | Portabilidad | Alto | Definir objetivo de despliegue | Instalacion automatizada validada | Entorno reconstruible con instrucciones |
| Gobernanza documental | Artefactos, versiones y seguridad necesitan control | Todo el pipeline | Operacion mantenible | Alto | Politicas de corpus | Auditoria de cambios | Trazabilidad completa por documento |

## 14. Conclusion

La arquitectura actual del sistema es coherente con un enfoque RAG modular: transforma PDFs en Markdown limpio, genera chunks estructurados, construye indices lexicos y vectoriales, combina resultados mediante retrieval hibrido y produce respuestas con un LLM alimentado por contexto evidencial. Las decisiones que sostienen el pipeline son la separacion por fases, la persistencia de artefactos intermedios, el uso de metadatos, la doble indexacion BM25/embeddings, la fusion RRF, el reranking opcional y la separacion entre recuperacion y generacion.

El principal valor tecnico de la arquitectura reside en su trazabilidad. Cada fase produce artefactos inspeccionables, y los chunks conservan campos que permiten conectar una respuesta con documentos, secciones, paginas y hashes de origen. Esta trazabilidad es especialmente importante en un sistema corporativo, donde no basta con generar una respuesta plausible: es necesario poder revisar de donde procede la evidencia.

Los compromisos mas importantes son la complejidad operativa, la necesidad de mantener sincronizados artefactos e indices, la dependencia de servicios externos para extraccion/limpieza/embeddings y la ausencia de una evaluacion formal completa en el estado actual. La calidad final no puede atribuirse a un unico modulo; depende de la cadena completa. Un indice correcto sobre chunks mal generados o un generador bien instruido con contexto irrelevante pueden producir resultados insatisfactorios.

Con la evidencia disponible, puede afirmarse que existe una implementacion funcional por modulos, con tests unitarios, persistencia local, retrieval hibrido y generacion basada en contexto. No puede afirmarse, sin evaluacion adicional, que el sistema alcance una precision determinada, que sea escalable a grandes volumenes, que cumpla normativas de seguridad o que las respuestas esten automaticamente verificadas afirmacion por afirmacion.

Las prioridades de mejora son claras: consolidar un dataset formal de evaluacion, versionar de forma estricta la relacion entre corpus, chunks e indices, sincronizar configuracion y documentacion, ampliar pruebas end-to-end, medir el impacto del reranking y reforzar seguridad si el sistema evoluciona hacia uso real por usuarios. Mantener trazabilidad y compatibilidad entre fases debe seguir siendo el criterio central de evolucion tecnica.
