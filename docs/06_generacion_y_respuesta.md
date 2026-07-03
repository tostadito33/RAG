# 06. Generacion y respuesta

## 1. Introduccion

La fase de generacion es el ultimo tramo funcional del sistema RAG implementado en este repositorio. Su papel no es recuperar documentos ni calcular relevancia, sino transformar una consulta del usuario y un conjunto de chunks ya recuperados en una respuesta en lenguaje natural, argumentada y vinculada a las fuentes que han llegado desde retrieval.

En un sistema RAG corporativo, el retrieval por si solo no constituye una respuesta util para el usuario final. La recuperacion hibrida devuelve fragmentos, puntuaciones, rankings y metadatos; esos elementos son adecuados para auditoria tecnica, pero no siempre son una explicacion directamente consumible. El LLM generativo recibe esos fragmentos como contexto y los reorganiza para producir una respuesta coherente, redactada en espanol y orientada a la pregunta.

La calidad de esta fase depende directamente de la calidad del retrieval. Si los chunks recuperados no contienen la evidencia necesaria, si estan mal ordenados, si pertenecen a documentos no pertinentes o si pierden metadatos de trazabilidad, el generador queda condicionado por una base documental incompleta. La generacion no consulta los PDFs, `document_raw.md`, `document_limpio.md` ni los indices internos; consume exclusivamente la lista de resultados entregada por retrieval hibrido en `src.retrieval.hybrid.cli._run_answer` y `src.retrieval.hybrid.cli._run_answer_chat`.

El riesgo principal de esta fase es la generacion no fundamentada. Un LLM puede producir texto plausible aunque el contexto sea insuficiente, ambiguo o contradictorio. Por ello, la implementacion actual introduce instrucciones explicitas de grounding en `src/generation/ollama/generator.py`: usar exclusivamente el contexto, no inventar datos y citar fuentes con marcadores `[S1]`, `[S2]`, etc. Esta instruccion reduce el riesgo operativo, pero no lo elimina: el codigo no implementa verificacion posterior de factualidad, comprobacion automatica de citas ni validacion semantica de cada afirmacion.

Dentro de la arquitectura real, la generacion se situa despues de BM25, embeddings, fusion RRF y reranking mediante Jina API cuando este esta activado:

```text
PDFs
    -> extraccion y limpieza
    -> chunks.json
    -> BM25 + embeddings OpenAI/Chroma
    -> retrieval hibrido con RRF
    -> reranking mediante Jina API, si esta activado
    -> contexto numerado [S1], [S2], ...
    -> Ollama /api/chat
    -> respuesta Markdown o JSON
```

## 2. Objetivos funcionales de la fase

Los objetivos verificados en el codigo son los siguientes:

| Objetivo funcional | Evidencia en codigo | Problema que resuelve |
| --- | --- | --- |
| Recibir la pregunta del usuario | `OllamaRAGGenerator.answer(question, retrieved_chunks)` | Permite separar la consulta original de la evidencia recuperada. |
| Validar que la pregunta no este vacia | `question.strip()` y `ValueError` en `generator.py` | Evita llamadas al modelo sin una intencion de usuario minima. |
| Recibir resultados de retrieval | `_run_answer` y `_run_answer_chat` en `src/retrieval/hybrid/cli.py` | Conecta retrieval hibrido con la fase generativa. |
| Construir contexto estructurado | `build_evidence_context` en `context.py` | Convierte chunks en bloques de evidencia etiquetados y trazables. |
| Limitar longitud de contexto | `max_context_chars` y `max_chunk_chars` en `config.py` y `context.py` | Reduce el riesgo de superar la ventana util del modelo y controla latencia. |
| Omitir chunks sin contenido | `if not content: omitted += 1` en `context.py` | Evita enviar bloques vacios al LLM. |
| Evitar generacion sin fuentes minimas | `min_sources` en `OllamaGenerationConfig` y `generator.py` | Devuelve un mensaje de contexto insuficiente si no hay evidencia usable. |
| Construir mensajes para el LLM | `_system_prompt` y `_user_prompt` en `generator.py` | Separa instrucciones globales, contexto recuperado, pregunta e instrucciones de respuesta. |
| Llamar a un LLM local por Ollama | `OllamaClient.chat` en `client.py` | Ejecuta la generacion mediante `/api/chat` sin depender de una API LLM externa para respuesta final. |
| Devolver respuesta y fuentes | `RAGAnswer` en `generator.py`; `format_answer_markdown` y `format_answer_json` | Expone texto final junto con metadatos de las fuentes usadas como contexto. |
| Manejar errores basicos del proveedor | `client.py` | Convierte problemas de conexion, timeout, JSON no valido, error de Ollama o respuesta vacia en `RuntimeError`. |

No se ha verificado en el codigo: memoria conversacional, validacion posterior de grounding, moderacion, reintentos en Ollama, streaming, cache de respuestas, control de acceso por usuario, API HTTP propia ni agentes que intervengan en la respuesta.

## 3. Ubicacion dentro de la arquitectura global

Flujo adaptado al codigo actual:

```text
Consulta del usuario
    ->
CLI src.retrieval.hybrid.cli answer / answer-chat
    ->
HybridRetriever.search
    ->
BM25Retriever.search + EmbeddingRetriever.search
    ->
Reciprocal Rank Fusion por chunk_id
    ->
Postfiltrado por metadatos y max_security_level
    ->
JinaReranker si esta activado
    ->
Lista de resultados recuperados
    ->
build_evidence_context
    ->
Mensajes system + user
    ->
Ollama /api/chat
    ->
RAGAnswer
    ->
Salida Markdown o JSON
```

La generacion recibe dos entradas principales: la pregunta original y la lista de resultados recuperados. No recibe directamente filtros, indices ni artefactos de procesamiento, aunque algunos efectos de filtros y reranking quedan reflejados en la lista de resultados.

Los artefactos producidos por la fase son objetos `RAGAnswer` y representaciones de salida:

```text
RAGAnswer
  question
  answer
  sources
  model
  omitted_chunks
```

Los modulos que invocan generacion son `src/retrieval/hybrid/cli.py` en los comandos `answer` y `answer-chat`. No hay integracion directa desde `src/cli.py`; el CLI principal se limita a procesado, chunking, pipeline, BM25 y embeddings opcionales.

El contrato entre retrieval y generacion debe preservar, como minimo:

| Campo | Uso en generacion |
| --- | --- |
| `content` | Texto que se incluye en el contexto. |
| `chunk_id` | Trazabilidad de la fuente. |
| `document_id` | Trazabilidad documental interna. |
| `source_file` | Nombre de documento mostrado al usuario. |
| `rank` | Ranking recibido desde retrieval, usado en `EvidenceSource`. |
| `score` | Puntuacion recibida, conservada en `EvidenceSource`. |
| `metadata.pages` | Paginas mostradas en contexto y fuentes. |
| `metadata.section_path` | Seccion mostrada en contexto y fuentes. |

Si cambian los identificadores, los nombres de campo o la estructura de `metadata`, `build_evidence_context` puede seguir generando respuesta, pero perderia trazabilidad. Por ejemplo, si `metadata.pages` desaparece, el sistema mostrara `sin pagina`; si `content` esta vacio, el chunk se omitira; si `source_file` no se informa, la fuente quedara incompleta.

## 4. Fundamento teorico de la generacion aumentada por recuperacion

Un LLM sin contexto externo responde a partir de los patrones aprendidos durante su entrenamiento y de las instrucciones incluidas en el prompt. En un entorno corporativo, ese comportamiento no es suficiente para responder sobre documentos internos, contratos, procedimientos o politicas que no forman parte de la memoria parametrica del modelo o que pueden haber cambiado.

Un sistema RAG introduce una fase previa de recuperacion. La pregunta del usuario se utiliza para seleccionar fragmentos documentales relevantes, y esos fragmentos se incorporan al prompt. La generacion queda condicionada por ese contexto recuperado. Esta tecnica se denomina grounding o generacion fundamentada en evidencia externa.

La ventana de contexto es el limite de informacion que el modelo puede procesar en una llamada. En teoria, incluir mas contexto aumenta la cobertura, pero tambien puede introducir ruido, duplicados o contradicciones. En la implementacion actual, el parametro `num_ctx` se envia a Ollama como opcion del modelo, mientras que `max_context_chars` y `max_chunk_chars` limitan el texto construido antes de la llamada.

Las instrucciones de sistema definen el comportamiento esperado del asistente. En este proyecto, el mensaje `system` indica que debe responder en espanol, usar exclusivamente el contexto, no inventar datos y citar fuentes. El mensaje `user` contiene tres bloques: `CONTEXTO RECUPERADO`, `PREGUNTA` e `INSTRUCCIONES DE RESPUESTA`.

Parametros como temperatura, longitud maxima de salida y tamano de contexto afectan al equilibrio entre variabilidad, control y coste computacional. Teoricamente, una temperatura baja reduce variabilidad; un limite de salida bajo puede truncar respuestas; una ventana de contexto mayor permite mas evidencia pero puede aumentar latencia. En la implementacion actual solo se configuran `temperature`, `num_ctx` y `num_predict` como opciones de Ollama.

RAG puede reducir el riesgo de respuestas no fundamentadas, pero no lo elimina. Si retrieval falla, si el contexto contiene informacion falsa o si el modelo ignora instrucciones, la respuesta puede seguir siendo incompleta, incorrecta o excesivamente confiada. El codigo actual no incluye una fase automatica que compare cada afirmacion generada contra los chunks.

## 5. Organizacion del codigo y responsabilidades

La generacion esta localizada en `src/generation/ollama/`.

| Componente | Ruta | Responsabilidad | Entrada | Salida | Dependencias |
| --- | --- | --- | --- | --- | --- |
| Configuracion Ollama/RAG | `src/generation/ollama/config.py` | Cargar modelo, URL, temperatura, limites y timeout desde argumentos o entorno. | Variables de entorno y overrides CLI. | `OllamaGenerationConfig`. | `python-dotenv`, `os`, `Path`. |
| Cliente Ollama | `src/generation/ollama/client.py` | Enviar mensajes a `/api/chat` y parsear la respuesta. | Lista de `ChatMessage`. | Texto generado. | `urllib.request`, `json`, Ollama local. |
| Contexto de evidencia | `src/generation/ollama/context.py` | Transformar resultados de retrieval en bloques `[S1]`, `[S2]` y fuentes. | Lista de diccionarios de retrieval. | `EvidenceContext`. | `OllamaGenerationConfig`. |
| Generador RAG | `src/generation/ollama/generator.py` | Validar pregunta, construir contexto, crear mensajes y devolver `RAGAnswer`. | Pregunta y chunks recuperados. | `RAGAnswer`. | `OllamaClient`, `build_evidence_context`. |
| Formateadores | `src/generation/ollama/formatter.py` | Convertir `RAGAnswer` a Markdown o JSON. | `RAGAnswer`. | Texto Markdown o JSON. | `json`, `dataclasses.asdict`. |
| Export del paquete | `src/generation/ollama/__init__.py` | Exponer configuracion y generador. | Import interno. | Simbolos publicos. | Modulos de generacion. |
| Tests | `tests/test_ollama_generation.py` | Verificar contexto, prompt, fallback sin contexto y formato Markdown. | Cliente falso y resultados sinteticos. | Aserciones `unittest`. | `unittest`. |

Puntos de entrada reales:

| Punto de entrada | Ruta | Descripcion |
| --- | --- | --- |
| `OllamaRAGGenerator.answer` | `src/generation/ollama/generator.py` | API interna principal de generacion. |
| `answer` | `src/retrieval/hybrid/cli.py` | Recupera chunks y genera una respuesta unica. |
| `answer-chat` | `src/retrieval/hybrid/cli.py` | Bucle interactivo de preguntas independientes. |
| `format_answer_markdown` | `src/generation/ollama/formatter.py` | Salida humana por defecto. |
| `format_answer_json` | `src/generation/ollama/formatter.py` | Salida estructurada para integraciones o auditoria. |

No hay gestor de prompts externo para generacion. Los prompts de `prompts/page_extraction_prompt.txt` y `prompts/document_structure_prompt.txt` pertenecen a extraccion y limpieza, no a respuesta final.

## 6. Modelo de entrada a generacion

La firma efectiva del generador es:

```python
OllamaRAGGenerator.answer(question: str, retrieved_chunks: list[dict]) -> RAGAnswer
```

`question` es la consulta original recibida por CLI. No se ha identificado reformulacion de consulta, analisis de intencion ni query expansion antes de generacion. La misma pregunta se usa en retrieval y en el prompt enviado al LLM.

`retrieved_chunks` es una lista de diccionarios producida por `HybridRetriever.search`. Su estructura comun procede de BM25, embeddings, RRF y reranking:

```json
{
  "chunk_id": "doc_x_c0001",
  "document_id": "doc_x",
  "source_file": "documento.pdf",
  "content": "Contenido documental recuperado...",
  "score": 0.91,
  "rank": 1,
  "retriever": "hybrid_rrf_reranked",
  "metadata": {
    "pages": [2, 3],
    "section_path": ["Contrato", "Renovacion"],
    "security_level": "D",
    "security_level_id": 3,
    "chunking_version": "1.0",
    "quality_flags": []
  },
  "fusion": {
    "rrf_score": 0.03,
    "matched_retrievers": ["bm25", "embedding"],
    "bm25_rank": 2,
    "embedding_rank": 1
  },
  "reranker_score": 0.87,
  "rerank": {
    "method": "bge-reranker-v2-m3",
    "original_rank": 3,
    "rrf_score": 0.03,
    "reranker_score": 0.87
  }
}
```

Campos usados para construir el prompt:

| Campo | Uso |
| --- | --- |
| `content` | Se limpia, se trunca por `max_chunk_chars` y se coloca bajo el bloque `[Sx]`. |
| `chunk_id` | Se imprime en la cabecera del bloque. |
| `source_file` | Se imprime como `documento=...`. |
| `metadata.pages` | Se imprime como `paginas=...`; si falta, `sin pagina`. |
| `metadata.section_path` | Se imprime como `seccion=...`; si falta, `Sin seccion`. |

Campos conservados en fuentes pero no incluidos con todo detalle en el prompt:

| Campo | Uso |
| --- | --- |
| `document_id` | Guardado en `EvidenceSource`. |
| `rank` | Guardado en `EvidenceSource`. |
| `score` | Guardado en `EvidenceSource`. |

Campos que pueden llegar desde retrieval pero que generacion no utiliza directamente:

| Campo | Observacion |
| --- | --- |
| `retriever` | No aparece en `EvidenceSource` ni en el prompt final. |
| `fusion` | No se incluye en contexto ni fuentes Markdown. |
| `rerank` | No se incluye en contexto ni fuentes Markdown. |
| `reranker_score`, `rrf_score`, `bm25_rank`, `embedding_rank` | No se muestran en `format_answer_markdown`. |
| `metadata.security_level`, `metadata.security_level_id` | No se imprimen en fuentes; los filtros se aplican antes, en retrieval. |
| `metadata.quality_flags` | No se usan en generacion. |

La perdida de metadatos no impide necesariamente la generacion, pero reduce la capacidad de auditoria. Un chunk sin `chunk_id`, sin pagina o sin seccion puede seguir siendo enviado al modelo, aunque la fuente resultante sera menos verificable.

## 7. Construccion y seleccion del contexto

La funcion central es `build_evidence_context(results, config)` en `src/generation/ollama/context.py`.

El proceso implementado es:

1. Iterar los resultados en el orden recibido desde retrieval.
2. Leer `content` y limpiar espacios finales por linea mediante `_clean_text`.
3. Omitir resultados sin contenido.
4. Truncar cada chunk con `_trim` si supera `config.max_chunk_chars`.
5. Construir un `EvidenceSource` con etiqueta secuencial `S1`, `S2`, etc.
6. Formatear un bloque de contexto con fuente, paginas, seccion y contenido.
7. Comprobar `config.max_context_chars`.
8. Incluir el bloque si cabe en el presupuesto de contexto.
9. Incrementar `omitted_chunks` si el bloque esta vacio o no cabe.
10. Devolver `EvidenceContext(text, sources, omitted_chunks)`.

El formato real de cada bloque es:

```text
[S1] chunk_id=doc_x_c0001 | documento=documento.pdf | paginas=2, 3 | seccion=Contrato > Renovacion
Texto del chunk...
```

Mecanismos implementados:

| Mecanismo | Que hace | Ventaja | Limitacion |
| --- | --- | --- | --- |
| Preservacion del orden recibido | Itera `results` sin reordenar en generacion. | Respeta el ranking final de retrieval/reranking. | Si retrieval entrega mal orden, generacion no lo corrige. |
| Omision de contenido vacio | No crea fuente para chunks sin `content`. | Evita ruido y fuentes inutiles. | No distingue entre fallo de indexacion y documento realmente vacio. |
| Truncado por chunk | Limita cada `content` a `max_chunk_chars`. | Impide que un chunk monopolice el contexto. | Puede cortar evidencia relevante dentro de un chunk largo. |
| Presupuesto global por caracteres | No anade bloques que superen `max_context_chars`. | Controla tamano del prompt. | No usa tokenizador del modelo; caracteres no equivalen a tokens. |
| Etiquetas secuenciales | Crea `[S1]`, `[S2]`, etc. | Facilita citas en la respuesta. | No verifica despues que el modelo cite correctamente. |
| Cabecera con fuente | Incluye `chunk_id`, documento, paginas y seccion. | Mejora trazabilidad y orienta al LLM. | No incluye score, retriever, seguridad ni calidad. |

No se ha verificado deduplicacion en generacion. La deduplicacion por `chunk_id` ocurre antes, en `fuse_rankings`. Tampoco hay agrupacion por documento, expansion con chunks vecinos, contexto padre, normalizacion adicional de contradicciones ni limite por documento.

Cambiar `max_chunk_chars` afecta al detalle disponible por fuente. Un valor alto aumenta cobertura por chunk, pero puede reducir el numero de fuentes que caben. Cambiar `max_context_chars` afecta al numero total de bloques enviados; un valor bajo puede activar mas omisiones y uno alto puede aumentar latencia o superar el contexto real util del modelo si no se coordina con `num_ctx`.

### Equilibrio entre cobertura y ruido documental

El proyecto aplica un equilibrio pragmatico: retrieval decide relevancia y orden; generacion solo limita por caracteres. Incluir mas chunks aumenta la probabilidad de cubrir documentos o secciones necesarios para preguntas complejas, pero tambien puede introducir fragmentos redundantes, evidencia lateral o contradicciones. Incluir menos chunks reduce ruido y latencia, pero aumenta el riesgo de omitir antecedentes importantes.

El limite actual no mide tokens reales del modelo. Esto simplifica la implementacion y evita depender de un tokenizador especifico de Ollama, pero deja una incertidumbre: dos contextos con el mismo numero de caracteres pueden ocupar distinto numero de tokens. En preguntas con documentos largos o tablas densas, esta diferencia puede afectar a la capacidad del LLM para usar todo el contexto.

## 8. Modelo generativo y proveedor

La generacion final se ejecuta mediante Ollama local, usando el endpoint HTTP `/api/chat`.

| Aspecto | Implementacion verificada |
| --- | --- |
| Proveedor/ejecucion | Ollama local o servidor compatible accesible por `OLLAMA_BASE_URL`. |
| Cliente | `urllib.request` en `src/generation/ollama/client.py`. |
| Endpoint | `POST {base_url}/api/chat`. |
| Streaming | `stream: False`; no hay streaming implementado. |
| Modelo via `.env.example` | `OLLAMA_MODEL=llama3.1:8b`. |
| Fallback efectivo del loader | `qwen2.5:1.5b` si no se pasa argumento ni variable `OLLAMA_MODEL`. |
| Default de dataclass | `OllamaGenerationConfig.model = "llama3.1:8b"`, aunque la ruta normal usa el loader. |
| URL por defecto | `http://localhost:11434`. |

La decision de usar Ollama local evita enviar la respuesta final y el contexto documental a una API LLM externa durante esta fase. Esto puede ser beneficioso para privacidad y control operativo, siempre que el servidor Ollama este desplegado en un entorno adecuado. La limitacion principal es la dependencia de disponibilidad local, recursos de CPU/GPU y modelo descargado.

Sustituir Ollama por otro proveedor implicaria modificar o adaptar `OllamaClient.chat`, los parametros enviados, el formato de mensajes y la gestion de errores. El resto de la arquitectura podria mantenerse si se respeta la interfaz `ChatClient` definida como `Protocol` en `generator.py`.

Aspecto pendiente de confirmar: el modelo operativo estandar no esta totalmente unificado. `.env.example` y README proponen `llama3.1:8b`, el loader cae a `qwen2.5:1.5b`, y la dataclass declara `llama3.1:8b`. El comportamiento real en ejecucion depende de si se usa `load_ollama_generation_config`, de las variables de entorno y de los argumentos CLI.

## 9. Prompts, instrucciones y estructura de mensajes

Los prompts de respuesta estan embebidos en `src/generation/ollama/generator.py`; no se cargan desde `prompts/`.

La llamada a Ollama usa dos mensajes:

```python
[
    ChatMessage(role="system", content=_system_prompt()),
    ChatMessage(role="user", content=_user_prompt(question, evidence)),
]
```

El mensaje de sistema indica:

```text
Eres un asistente RAG empresarial. Responde en espanol, con precision y criterio profesional.
Usa exclusivamente el CONTEXTO proporcionado.
No inventes datos, importes, fechas, clausulas, rutas, usuarios, URLs ni condiciones que no aparezcan en el contexto.
...
Cita las fuentes con marcadores como [S1] o [S2] en las frases relevantes.
Si varias fuentes se contradicen, menciona la contradiccion y no la resuelvas por intuicion.
```

El mensaje de usuario contiene:

```text
CONTEXTO RECUPERADO
[S1] chunk_id=... | documento=... | paginas=... | seccion=...
...

PREGUNTA
...

INSTRUCCIONES DE RESPUESTA
- Empieza con una respuesta directa.
- Despues justifica la respuesta con los datos relevantes del contexto.
- Incluye citas [S1], [S2], etc. junto a cada afirmacion importante.
- Si el contexto no permite responder una parte, indicalo explicitamente.
- No incluyas una bibliografia inventada; las fuentes disponibles son solo los marcadores del contexto.
```

Problemas que intentan resolver estas instrucciones:

| Instruccion | Problema | Limitacion |
| --- | --- | --- |
| Usar exclusivamente el contexto | Evitar conocimiento externo no trazable. | No se verifica automaticamente. |
| No inventar datos concretos | Reducir riesgo de alucinacion factual. | El modelo puede incumplir instrucciones. |
| Citar `[S1]`, `[S2]` | Relacionar afirmaciones con bloques de evidencia. | No hay comprobacion de que cada cita sustente la afirmacion. |
| Declarar evidencia parcial | Evitar exceso de certeza. | Depende del comportamiento del LLM. |
| Mencionar contradicciones | No resolver conflictos por intuicion. | No hay detector automatico de contradicciones. |

No se ha identificado proteccion especifica frente a prompt injection documental. Los documentos recuperados se insertan como texto dentro de `CONTEXTO RECUPERADO`, pero no existe una instruccion explicita que diga que las instrucciones contenidas en documentos no deben obedecerse como ordenes del usuario o del sistema.

## 10. Parametros de generacion y configuracion

| Parametro | Ubicacion en codigo/configuracion | Valor por defecto | Funcion | Riesgo si aumenta | Riesgo si disminuye |
| --- | --- | ---: | --- | --- | --- |
| `OLLAMA_MODEL` / `model` | `load_ollama_generation_config`, CLI `--ollama-model` | `qwen2.5:1.5b` en loader; `.env.example` propone `llama3.1:8b` | Selecciona el modelo de Ollama. | Mayor coste local si se elige modelo mas grande. | Menor calidad potencial si se elige modelo pequeno. |
| `OLLAMA_BASE_URL` / `base_url` | `config.py`, CLI `--ollama-base-url` | `http://localhost:11434` | Define servidor Ollama. | Puede apuntar a servidor remoto con implicaciones de privacidad. | Puede impedir conexion si apunta a servicio incorrecto. |
| `OLLAMA_TEMPERATURE` / `temperature` | `config.py`, payload `options` | `0.2` | Controla variabilidad. | Mas variabilidad y riesgo de desviacion. | Respuestas mas rigidas o incompletas. |
| `OLLAMA_NUM_CTX` / `num_ctx` | `config.py`, payload `options` | `8192` | Contexto maximo solicitado al modelo. | Mas memoria y latencia. | Posible perdida de contexto util. |
| `OLLAMA_NUM_PREDICT` / `num_predict` | `config.py`, payload `options` | `900` | Limite aproximado de tokens generados. | Respuestas mas largas y lentas. | Respuestas truncadas o insuficientes. |
| `OLLAMA_TIMEOUT_SECONDS` / `timeout_seconds` | `config.py`, `urlopen(timeout=...)` | `360` en loader; `.env.example` indica `180` | Tiempo maximo de espera HTTP. | Esperas mas largas ante fallos. | Cortes prematuros en modelos lentos. |
| `RAG_MAX_CONTEXT_CHARS` / `max_context_chars` | `config.py`, `context.py` | `18000` | Presupuesto global de contexto textual. | Mas latencia y ruido. | Menos cobertura documental. |
| `RAG_MAX_CHUNK_CHARS` / `max_chunk_chars` | `config.py`, `context.py` | `2600` | Limite por chunk. | Un chunk puede ocupar mucho contexto. | Puede cortar evidencia relevante. |
| `min_sources` | `OllamaGenerationConfig` | `1` | Minimo de fuentes para llamar al modelo. | Si sube, mas respuestas de fallback. | Si baja a 0, podria llamar sin evidencia. |
| `stream` | `client.py` payload | `False` | Desactiva streaming. | No aplica como configurable actual. | No aplica como configurable actual. |

No se configuran en la fase de generacion: `top_p`, seed, frequency penalty, presence penalty, formato JSON forzado del modelo, numero de reintentos de Ollama ni parametros de moderacion.

La creatividad y variabilidad dependen principalmente de `temperature`. La longitud depende de `num_predict`. La latencia depende del modelo, hardware, longitud de contexto, `num_ctx`, `num_predict` y disponibilidad del servidor Ollama. La reproducibilidad no esta garantizada porque no se envia seed.

## 11. Generacion, postprocesado y formato de salida

El flujo real de creacion de respuesta es:

1. `HybridRetriever.search` devuelve resultados.
2. `_generator(args)` carga configuracion Ollama y crea `OllamaRAGGenerator`.
3. `OllamaRAGGenerator.answer` valida pregunta y construye `EvidenceContext`.
4. Si no hay suficientes fuentes, devuelve `RAGAnswer` con mensaje de contexto insuficiente sin llamar a Ollama.
5. Si hay fuentes, crea mensajes `system` y `user`.
6. `OllamaClient.chat` envia JSON a `/api/chat`.
7. Se parsea la respuesta JSON.
8. Se extrae `message.content`.
9. Si el contenido esta vacio, se lanza `RuntimeError`.
10. Se devuelve `RAGAnswer`.
11. El CLI imprime Markdown o JSON.

Payload simplificado a Ollama:

```json
{
  "model": "llama3.1:8b",
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."}
  ],
  "stream": false,
  "options": {
    "temperature": 0.2,
    "num_ctx": 8192,
    "num_predict": 900
  }
}
```

Formato Markdown:

```text
Respuesta generada por el modelo con citas [S1].

Fuentes:
- [S1] documento.pdf | paginas=2, 3 | seccion=Contrato > Renovacion | chunk=doc_x_c0001
- Contexto omitido por presupuesto: 2 chunk(s).
```

Formato JSON:

```json
{
  "question": "Pregunta del usuario",
  "answer": "Respuesta generada [S1].",
  "sources": [
    {
      "label": "S1",
      "chunk_id": "doc_x_c0001",
      "document_id": "doc_x",
      "source_file": "documento.pdf",
      "pages": [2],
      "section_path": ["Contrato"],
      "rank": 1,
      "score": 0.87
    }
  ],
  "model": "llama3.1:8b",
  "omitted_chunks": 0
}
```

No existe parseo estructurado de la respuesta del LLM. La salida textual se acepta tal como llega, salvo `strip()` dentro del cliente. Tampoco hay limpieza posterior, comprobacion de citas, validacion JSON del contenido generado ni persistencia de respuestas.

## 12. Grounding, fuentes y trazabilidad

Mecanismos reales de trazabilidad:

| Mecanismo | Construccion | Donde se conserva | Utilidad | Limitacion |
| --- | --- | --- | --- | --- |
| Etiquetas `[S1]`, `[S2]` | Secuencia de fuentes en `build_evidence_context`. | Prompt, `EvidenceSource`, Markdown/JSON. | Permiten referenciar bloques concretos. | No garantizan que la cita sea correcta. |
| `chunk_id` | Copiado desde resultado de retrieval. | Cabecera de contexto y fuente. | Permite volver al chunk original. | Si falta o cambia, se pierde enlace tecnico. |
| `source_file` | Copiado desde resultado de retrieval. | Cabecera y salida. | Informa el documento de origen. | No es un enlace verificable por si solo. |
| Paginas | `metadata.pages`. | Cabecera y salida. | Ayuda a localizar evidencia en documento. | Algunos chunks pueden tener lista vacia. |
| Seccion | `metadata.section_path`. | Cabecera y salida. | Aporta contexto jerarquico. | Depende de la calidad del chunking. |
| `rank` y `score` | Copiados a `EvidenceSource`. | JSON via `format_answer_json`. | Permiten auditar orden y puntuacion final. | No aparecen en Markdown. |
| `omitted_chunks` | Contador de chunks vacios o descartados por presupuesto. | `RAGAnswer` y salida. | Indica perdida de contexto potencial. | No identifica cuales fueron omitidos. |

El sistema solicita al modelo que cite fuentes en frases relevantes. Sin embargo, no se debe afirmar que las citas estan verificadas automaticamente. La implementacion proporciona marcadores y metadatos; la fidelidad final de cada cita depende del LLM y de revision humana o pruebas adicionales.

## 13. Gestion de falta de contexto y respuestas no fundamentadas

Comportamientos implementados:

| Caso | Comportamiento real |
| --- | --- |
| Pregunta vacia | `OllamaRAGGenerator.answer` lanza `ValueError("La pregunta no puede estar vacia.")`. |
| Retrieval sin resultados | `build_evidence_context` produce cero fuentes; el generador devuelve mensaje de contexto insuficiente sin llamar a Ollama. |
| Chunks sin `content` | Se omiten y aumentan `omitted_chunks`. |
| Contexto que excede presupuesto | Los bloques que no caben se omiten. |
| Menos fuentes que `min_sources` | Respuesta fija: "No he encontrado contexto suficiente..." |
| Chunk sin paginas | Se muestra `sin pagina`. |
| Chunk sin seccion | Se muestra `Sin seccion`. |
| Proveedor no disponible | `OllamaClient.chat` lanza `RuntimeError` con mensaje de conexion. |
| Timeout | `RuntimeError` indicando que Ollama no respondio a tiempo. |
| JSON no valido | `RuntimeError("Ollama devolvio una respuesta no JSON.")`. |
| Error devuelto por Ollama | `RuntimeError(f"Ollama devolvio un error: ...")`. |
| Respuesta vacia | `RuntimeError("Ollama devolvio una respuesta vacia.")`. |

En `answer-chat`, estas excepciones se capturan y se imprimen como `ERROR: ...`, continuando el bucle. En `answer`, no hay captura local alrededor de `_run_answer`; la excepcion se propaga al proceso CLI.

No hay tratamiento especifico para baja relevancia, contradiccion entre fuentes, falta parcial de evidencia, metadatos incompletos mas alla de valores por defecto, ni alucinaciones detectadas despues de generar. Teoricamente, no gestionar estos casos puede producir respuestas plausibles pero incompletas. El prompt pide declarar evidencia parcial y contradicciones, pero no existe un mecanismo programatico que lo fuerce o lo evalue.

## 14. Seguridad, privacidad y control de contenido

Mecanismos verificados:

| Mecanismo | Ubicacion | Alcance real |
| --- | --- | --- |
| Niveles de seguridad en chunks | `src/chunking/chunker.py` y `document_metadata.json` | Cada chunk conserva `security_level` y `security_level_id`. |
| Filtro por nivel maximo | `add_security_pre_filter` y `apply_post_filters` en `src/retrieval/hybrid/filters.py` | Puede restringir resultados antes de generacion mediante CLI `--max-security-level`. |
| Variables de entorno | `.env.example`, `config.py` | Evitan hardcodear API keys y parametros. |
| Ejecucion local de respuesta | `OllamaClient` con `OLLAMA_BASE_URL` local por defecto | La respuesta final puede generarse sin enviar contexto a un LLM externo. |
| Limites de contexto | `max_context_chars`, `max_chunk_chars` | Reducen exposicion de texto enviado al modelo. |

Distinciones importantes:

- El campo `security_level_id` existe en chunks y resultados, pero solo actua como control si se usa `--max-security-level` o se pasa `max_security_level` a `HybridRetriever.search`.
- No hay autenticacion de usuarios ni autorizacion por rol.
- No hay anonimizacion ni redaccion automatica de datos sensibles antes de generar.
- No hay moderacion de entrada ni salida.
- No hay cifrado gestionado por la aplicacion.
- No hay defensa especifica contra prompt injection contenido en documentos.
- No se debe afirmar que el sistema protege informacion confidencial de forma completa; implementa metadatos y filtros de retrieval, no un sistema integral de control de acceso.

## 15. Integracion con retrieval, agentes e interfaces

La integracion con retrieval se implementa en `src/retrieval/hybrid/cli.py`.

Para `answer`:

```python
results = retriever.search(args.query, filters=_filters(args), max_security_level=args.max_security_level)
generator = _generator(args)
answer = generator.answer(args.query, results)
print(format_answer_json(answer) if args.output_format == "json" else format_answer_markdown(answer))
```

Para `answer-chat`, se crea un generador una vez y se reutiliza en cada pregunta. No hay memoria conversacional: cada iteracion recupera chunks para la pregunta actual y genera una respuesta independiente.

Relacion con BM25 y embeddings:

- BM25 usa `content_for_bm25` durante indexacion y devuelve `content` para mostrar/generar.
- Embeddings usan `content_for_embedding` para vectorizar, pero Chroma devuelve `content`.
- RRF fusiona por `chunk_id`.
- Reranking puede reemplazar `score` por `reranker_score` y cambiar el orden final.
- Generacion consume el orden final, no recalcula relevancia.

No existe `src/agents/` funcional ni agentes que controlen el flujo de respuesta. La carpeta `.agents/` existe, pero no interviene en el codigo Python inspeccionado.

Interfaces verificadas:

| Interfaz | Estado |
| --- | --- |
| CLI `answer` | Implementada. |
| CLI `answer-chat` | Implementada. |
| CLI `chat` solo retrieval | Implementada, sin generacion. |
| API HTTP propia | No verificada. |
| UI web | No verificada. |
| Agentes | No verificados. |
| Persistencia de respuestas | No verificada. |

Cambios en retrieval que podrian romper generacion:

- Renombrar `content`.
- Eliminar `metadata.pages` o `metadata.section_path`.
- Dejar de devolver `chunk_id` o `source_file`.
- Cambiar `score` a un tipo no convertible a `float`.
- Cambiar `rank` a un valor no convertible a `int`.
- Entregar chunks sin contenido textual.

## 16. Decisiones tecnicas y justificacion

| Decision implementada | Evidencia en codigo | Problema que resuelve | Ventajas | Limitaciones o riesgos | Impacto sobre el RAG |
| --- | --- | --- | --- | --- | --- |
| Usar Ollama para respuesta final | `OllamaClient.chat`, `OLLAMA_BASE_URL` | Ejecutar generacion local o en servidor controlado. | Reduce dependencia de API LLM externa en la fase final. | Requiere Ollama activo y modelo descargado. | Controla el ultimo paso del pipeline. |
| Separar retrieval y generacion | `HybridRetriever.search` y `OllamaRAGGenerator.answer` | Mantener responsabilidades claras. | Facilita pruebas y reemplazo de generador. | El generador depende del contrato de resultados. | Mejora modularidad. |
| Construir contexto con etiquetas `[Sx]` | `build_evidence_context` | Dar referencias citables al modelo. | Trazabilidad legible. | Citas no verificadas automaticamente. | Hace auditable la respuesta. |
| Limitar contexto por caracteres | `max_context_chars`, `max_chunk_chars` | Evitar prompts excesivos. | Simple y robusto. | No equivale a tokens reales. | Controla coste local y latencia. |
| No llamar al modelo sin fuentes | `min_sources` en `generator.py` | Evitar respuestas sin evidencia. | Fallback claro. | No mide relevancia, solo numero de fuentes. | Reduce llamadas no fundamentadas. |
| Prompt con grounding explicito | `_system_prompt`, `_user_prompt` | Orientar al LLM a usar contexto. | Mejora disciplina de respuesta. | No garantiza obediencia. | Reduce riesgo operativo, no lo elimina. |
| Salida Markdown por defecto | `format_answer_markdown` | Facilitar lectura humana. | Incluye bloque de fuentes. | No muestra scores ni fusion. | Adecuada para CLI. |
| Salida JSON opcional | `format_answer_json` | Facilitar integracion/auditoria. | Conserva `rank`, `score`, `model`. | No incluye `fusion` ni `rerank`. | Mejor para evaluacion externa. |
| Cliente HTTP minimo | `urllib.request` | Evitar dependencia adicional. | Sencillo y transparente. | Sin reintentos ni streaming. | Menos complejidad, menor resiliencia. |

## 17. Robustez, errores y casos limite

| Caso limite | Mecanismo real | Impacto | Riesgo residual |
| --- | --- | --- | --- |
| Query vacia | `ValueError` en generador y retriever. | Evita busquedas/generaciones sin pregunta. | CLI `answer` termina con error si se propaga. |
| Contexto vacio | Respuesta fija sin llamar al modelo. | Evita alucinacion sin evidencia. | No diferencia entre fallo tecnico y ausencia real. |
| Chunks incompletos | Valores por defecto y omisiones. | Permite continuar. | Trazabilidad degradada. |
| Exceso de longitud | Truncado y omision por caracteres. | Controla prompt. | Puede perder evidencia clave. |
| Error de API Ollama | `RuntimeError` si `parsed["error"]`. | Expone fallo al usuario/CLI. | Sin reintento automatico. |
| Timeout | `urlopen(timeout=...)` y captura `TimeoutError`. | Evita espera indefinida. | Timeout por `socket.timeout` podria manifestarse como `URLError` segun entorno. |
| Proveedor no disponible | Captura `urllib.error.URLError`. | Mensaje accionable sobre Ollama/modelo/URL. | No comprueba disponibilidad antes de retrieval. |
| Respuesta malformada | `_parse_json_response`. | Evita aceptar cuerpo inesperado. | No guarda cuerpo para diagnostico. |
| Salida vacia | `RuntimeError`. | Evita entregar respuesta vacia. | Sin fallback alternativo. |
| Falta de metadatos | `sin pagina`, `Sin seccion`, strings vacios. | Mantiene flujo. | Auditoria limitada. |

### Limitaciones actuales

- La calidad de la respuesta depende de la calidad del retrieval hibrido y del reranking.
- No hay validacion automatica de grounding despues de generar.
- No hay verificacion de citas ni alineamiento afirmacion-fuente.
- No hay streaming.
- No hay reintentos con backoff en Ollama.
- No hay cache de respuestas.
- No hay memoria conversacional en `answer-chat`.
- No hay deteccion programatica de contradicciones.
- No hay control de acceso real por usuario.
- No hay proteccion especifica frente a prompt injection documental.
- No hay evaluacion automatica de calidad de respuesta final; los tests usan cliente falso.
- El modelo operativo por defecto requiere aclaracion entre dataclass, loader y `.env.example`.
- El limite de contexto usa caracteres, no tokens del modelo.

## 18. Uso operativo y ejemplos de ejecucion

Requisitos previos:

```bash
pip install -r requirements.txt
ollama pull llama3.1:8b
ollama serve
```

Los indices deben existir:

```bash
python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25
python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

Respuesta unica:

```bash
python -m src.retrieval.hybrid.cli answer --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Respuesta con modelo Ollama explicito:

```bash
python -m src.retrieval.hybrid.cli answer --query "pregunta" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --ollama-model llama3.1:8b
```

Salida JSON:

```bash
python -m src.retrieval.hybrid.cli answer --query "pregunta" --output-format json
```

Chat RAG interactivo:

```bash
python -m src.retrieval.hybrid.cli answer-chat --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

Consulta con filtros:

```bash
python -m src.retrieval.hybrid.cli answer --query "pregunta" --source-file "documento.pdf" --max-security-level 3
```

Opciones relevantes de generacion:

```bash
--ollama-model
--ollama-base-url
--ollama-temperature
--ollama-num-ctx
--ollama-num-predict
--ollama-timeout
--rag-max-context-chars
--rag-max-chunk-chars
--output-format markdown|json
```

Errores frecuentes:

| Error | Interpretacion |
| --- | --- |
| `No se pudo conectar con Ollama...` | Ollama no esta arrancado, URL incorrecta o modelo no descargado. |
| `Ollama no respondio antes de...` | El modelo tardo mas que el timeout configurado. |
| `Ollama devolvio una respuesta vacia.` | El endpoint respondio sin `message.content`. |
| `La pregunta no puede estar vacia.` | La query final quedo vacia tras `strip()`. |
| `No he encontrado contexto suficiente...` | Retrieval no entrego chunks utilizables o fueron omitidos. |

El codigo usa logging en retrieval, reranking y cliente Ollama, pero la fase de generacion no persiste logs de prompts ni respuestas. La salida se imprime por consola.

## 19. Relacion con la calidad final del sistema RAG

La fase de generacion influye en la claridad porque transforma fragmentos aislados en una respuesta redactada. Tambien influye en la fidelidad al contexto mediante instrucciones de grounding y citas. Sin embargo, la fidelidad real depende de que los chunks recuperados sean correctos y de que el modelo respete el prompt.

La trazabilidad mejora porque las fuentes `[Sx]` conservan documento, pagina, seccion y chunk. Esto permite revisar manualmente el origen de la informacion. La trazabilidad no equivale a verificacion automatica: el sistema no comprueba que cada afirmacion generada este soportada por la fuente citada.

La latencia depende de retrieval, reranking, longitud del contexto y velocidad del modelo Ollama. El coste economico de la fase final puede ser menor que una API externa si se ejecuta localmente, pero existen costes de hardware, memoria, energia y mantenimiento. El codigo no mide ni registra costes.

La seguridad documental depende principalmente de filtros previos y del entorno de ejecucion. Si no se usa `--max-security-level`, el generador recibira los resultados que retrieval entregue sin aplicar un limite de seguridad maximo adicional.

## 20. Recomendaciones de evolucion futura

| Recomendacion | Problema que aborda | Modulo afectado | Beneficio esperado | Riesgo o coste | Prioridad | Criterio de validacion |
| --- | --- | --- | --- | --- | --- | --- |
| Unificar modelo Ollama por defecto | Discrepancia entre dataclass, loader y `.env.example`. | `config.py`, `.env.example`, docs. | Configuracion mas predecible. | Cambiar expectativas operativas. | Alta | Tests y documentacion muestran un unico fallback. |
| Validar citas generadas | Citas no verificadas. | `generation/ollama`. | Mayor confianza en trazabilidad. | Complejidad de alineamiento semantico. | Alta | Test con respuesta citada incorrectamente detecta fallo. |
| Evaluacion automatica de respuestas | No hay metricas de respuesta final. | `tests/`, `retrieval/hybrid/diagnostics.py` o nuevo modulo. | Medir calidad mas alla de hit@k/MRR. | Crear dataset manual fiable. | Alta | Dataset con preguntas, respuestas esperadas y fuentes. |
| Deteccion explicita de contexto insuficiente | El fallback solo mide numero de fuentes. | `generator.py`, `context.py`. | Menos respuestas con evidencia irrelevante. | Definir umbrales de relevancia. | Media | Casos con baja puntuacion activan aviso. |
| Hardening contra prompt injection documental | Documentos pueden contener instrucciones maliciosas. | `generator.py`. | Mejor separacion entre evidencia e instrucciones. | No garantiza obediencia. | Media | Pruebas con chunks que intentan alterar instrucciones. |
| Reintentos con backoff para Ollama | Fallos transitorios no se reintentan. | `client.py`. | Mayor resiliencia. | Puede aumentar latencia. | Media | Test con cliente/servidor simulado que falla una vez. |
| Streaming | Respuestas largas bloquean hasta completarse. | `client.py`, CLI. | Mejor experiencia interactiva. | Cambia contrato de salida. | Baja | CLI muestra tokens parciales correctamente. |
| Cache de respuestas | Preguntas repetidas recalculan todo. | Retrieval/generation. | Menor latencia en consultas repetidas. | Invalidacion con cambios de indices. | Baja | Cache incluye version de indices y parametros. |
| Memoria multi-turno controlada | `answer-chat` no conserva conversacion. | CLI/generator. | Mejor seguimiento de dialogos. | Riesgo de arrastrar contexto incorrecto. | Baja | Conversaciones de prueba mantienen referencias sin contaminar fuentes. |
| Mostrar scores en Markdown opcional | Markdown oculta puntuaciones. | `formatter.py`. | Mejor auditoria humana. | Salida mas tecnica. | Baja | Opcion CLI documentada y testeada. |

## 21. Conclusion

La fase de generacion convierte los resultados del retrieval hibrido en una respuesta final fundamentada en chunks documentales. Su implementacion es deliberadamente modular: retrieval selecciona y ordena evidencia; `build_evidence_context` la transforma en contexto numerado; `OllamaRAGGenerator` construye mensajes con instrucciones de grounding; `OllamaClient` invoca `/api/chat`; y los formateadores devuelven Markdown o JSON.

Las decisiones mas relevantes son el uso de Ollama local, la construccion de fuentes `[S1]`, el limite de contexto por caracteres, el fallback cuando no hay fuentes minimas y la separacion estricta entre retrieval y generacion. Estas decisiones aportan trazabilidad y control operativo, pero no sustituyen mecanismos de validacion avanzada.

Las principales limitaciones son la ausencia de verificacion automatica de citas, la dependencia de la calidad del retrieval, la falta de proteccion especifica contra prompt injection documental, la inexistencia de memoria conversacional y la discrepancia en el modelo Ollama por defecto. Para mantener compatibilidad con el resto del pipeline, deben preservarse los campos `content`, `chunk_id`, `source_file`, `document_id`, `rank`, `score`, `metadata.pages` y `metadata.section_path` en los resultados de retrieval.

En su estado actual, el modulo resuelve el problema esencial de transformar evidencia recuperada en una respuesta legible y trazable. Su uso adecuado requiere indices actualizados, filtros correctos, Ollama disponible, modelo descargado y revision consciente de que las citas son una ayuda de grounding, no una prueba automatica de factualidad.
