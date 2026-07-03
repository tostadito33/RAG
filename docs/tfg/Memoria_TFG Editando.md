# Diseño e Implementación de un Sistema RAG Empresarial Híbrido para Recuperación Inteligente de Información

TFG\_ID: PQQOBQX

Tipo I. TFG con desarrollo de software y/o hardware.

## 5.1. Portada

\[Pendiente de completar según el modelo oficial de la universidad: título, autor, tutor/es, titulación, centro, curso académico y fecha de defensa.\]

## 5.2. Dedicatoria

\[Apartado opcional.\]

## 5.3. Agradecimientos

\[Apartado opcional.\]

## 5.4. Índice de contenidos

\[Pendiente de completar a partir de los estilos de título del documento final.\]

## 5.5. Índice de ilustraciones

\[Pendiente de completar cuando se incorporen las figuras definitivas.\]

## 5.6. Índice de tablas

\[Pendiente de completar cuando se incorporen las tablas definitivas.\]

## 5.7. Introducción

En los últimos años, la inteligencia artificial ha experimentado un avance especialmente relevante en el ámbito del procesamiento del lenguaje natural. La aparición de arquitecturas basadas en mecanismos de atención, introducidas de forma destacada en el trabajo *Attention Is All You Need*, supuso un cambio de paradigma respecto a los modelos secuenciales tradicionales, como las redes neuronales recurrentes y las arquitecturas LSTM. A partir de este enfoque se desarrollaron modelos de lenguaje de gran tamaño capaces de generar texto, resumir documentos, responder preguntas y asistir en tareas complejas de análisis de información.

Sin embargo, los modelos de lenguaje presentan limitaciones importantes cuando se aplican de forma directa a entornos empresariales. Su conocimiento depende de los datos utilizados durante el entrenamiento, por lo que no pueden acceder por sí mismos a documentación interna, privada o actualizada de una organización. Además, pueden generar respuestas aparentemente coherentes pero no respaldadas por datos reales, fenómeno conocido como alucinación. Estas limitaciones reducen su utilidad en escenarios donde la exactitud, la trazabilidad y el control de acceso a la información son requisitos críticos.

Esta problemática es especialmente relevante en organizaciones que disponen de grandes volúmenes de conocimiento distribuido en manuales, documentación técnica, procedimientos internos, tickets de soporte y bases de datos corporativas. En estos contextos, la información puede estar dispersa, redactada con distintos niveles de detalle, sujeta a cambios frecuentes y restringida según el perfil del usuario. Por tanto, no basta con generar respuestas en lenguaje natural: el sistema debe recuperar información autorizada, pertinente y verificable antes de responder.

La técnica *Retrieval-Augmented Generation* (RAG) surge como una respuesta a estas limitaciones. Un sistema RAG combina un mecanismo de recuperación de información con un modelo de lenguaje. Antes de generar una respuesta, el sistema localiza fragmentos relevantes en una base de conocimiento documental y los incorpora como contexto al modelo generativo. De esta forma, las respuestas pueden fundamentarse en información corporativa concreta, actualizada y verificable, reduciendo la dependencia exclusiva del conocimiento interno del modelo.

El presente Trabajo Fin de Grado aborda el diseño e implementación de un sistema RAG empresarial híbrido orientado a la recuperación inteligente de información. La solución se centra en el procesamiento de documentación corporativa con estructura semántica, la construcción de índices de búsqueda, la recuperación de fragmentos relevantes mediante técnicas léxicas y vectoriales, la fusión y reordenación de resultados, y la generación de respuestas contextualizadas mediante un modelo de lenguaje.

El proyecto se enmarca en un contexto empresarial real vinculado a la empresa AHORA. El objetivo final es implementar la solución de forma funcional como un asistente conversacional capaz de consultar conocimiento corporativo y proporcionar respuestas fundamentadas en la documentación disponible.

Desde el punto de vista académico y técnico, el interés del trabajo reside en adaptar técnicas actuales de recuperación aumentada a un escenario empresarial real. El problema no consiste únicamente en conectar un modelo de lenguaje a un conjunto de documentos, sino en diseñar un flujo completo que permita extraer información útil, conservar su estructura, dividirla en fragmentos recuperables, combinar estrategias de búsqueda, filtrar resultados no autorizados y generar respuestas trazables. Por ello, el proyecto considera requisitos propios de un entorno productivo: modularidad, mantenibilidad, seguridad, control de acceso documental, integración con sistemas existentes y posibilidad de despliegue en distintas organizaciones.

\[Figura: Arquitectura conceptual de un sistema RAG empresarial que conecta documentación corporativa, tickets, base de datos, recuperación híbrida, modelo de lenguaje e interfaz de usuario\]

## 5.8. Objetivos

### Objetivo general

El objetivo general del proyecto es diseñar e implementar un sistema RAG empresarial híbrido para consultar documentación corporativa en PDF mediante lenguaje natural, preservando trazabilidad documental y combinando extracción, limpieza, chunking, indexación BM25, embeddings, recuperación híbrida, fusión de rankings, reordenación de candidatos y generación de respuestas fundamentadas en evidencias recuperadas.

### Objetivos específicos

1. Analizar el problema de acceso a documentación corporativa dispersa y las limitaciones de las consultas manuales o puramente léxicas sobre documentos completos.
2. Diseñar un flujo de ingesta para PDFs que genere artefactos intermedios trazables y compatibles con fases posteriores.
3. Implementar una fase de extracción y limpieza que transforme PDFs en `document_raw.md`, `document_limpio.md` y `document_metadata.json`.
4. Conservar metadatos de procedencia, hash, estado de procesamiento y nivel de seguridad documental.
5. Implementar una estrategia de segmentación semántica y jerárquica que genere `chunks.json` a partir del documento limpio y de sus metadatos.
6. Construir un índice BM25 local sobre el campo `content_for_bm25` para recuperación léxica.
7. Construir una base vectorial persistente con embeddings de OpenAI y Chroma sobre el campo `content_for_embedding`.
8. Implementar un recuperador híbrido que combine resultados BM25 y vectoriales mediante Reciprocal Rank Fusion.
9. Incorporar una fase de reordenación de candidatos con un reranker BGE local cuando esté habilitado en la configuración.
10. Aplicar filtros técnicos por metadatos, incluyendo documento, fichero fuente, versión de chunking y nivel máximo de seguridad.
11. Construir un contexto evidencial con fuentes identificadas y generar respuestas mediante Ollama usando únicamente los fragmentos recuperados.
12. Proporcionar interfaces de uso mediante CLI, chat interactivo y una interfaz web local, incluyendo exposición temporal mediante ngrok con alcance de demostración.
13. Disponer de pruebas unitarias y utilidades de diagnóstico que validen contratos, filtros, fusión, reranking y métricas de retrieval cuando exista un dataset con ground truth.

### Alcance incluido

El alcance implementado incluye el pipeline documental sobre PDFs, los artefactos `document_raw.md`, `document_limpio.md`, `document_metadata.json` y `chunks.json`, la construcción de índices BM25 y Chroma, la recuperación híbrida con RRF, el reranking local BGE, la construcción de contexto para generación, la respuesta con Ollama, la CLI de consulta y una interfaz web local. También incluye metadatos de seguridad y filtrado por nivel máximo de seguridad en retrieval.

### Elementos parciales

La evaluación cuantitativa está implementada a nivel de infraestructura mediante hit@k y MRR, pero no se ha encontrado un dataset estable bajo `data/evaluation/` que permita presentar resultados globales. La exposición mediante ngrok está implementada como túnel temporal para la interfaz local, pero depende de instalación y configuración externas. La trazabilidad por página existe como campo en los chunks, aunque puede quedar vacía si el documento limpio no conserva marcadores de página.

### Elementos conceptuales

La integración con un ecosistema empresarial más amplio, agentes de tickets, consultas a bases de datos o enrutamiento multiagente no está implementada en este repositorio. Estos elementos solo pueden tratarse como contexto conceptual o trabajo futuro, salvo que se aporte evidencia externa adicional.

### Funcionalidades fuera de alcance

Quedan fuera del alcance actual la ingesta funcional de formatos no PDF, el entrenamiento desde cero de modelos de lenguaje, la construcción de una base vectorial desde bajo nivel, la autenticación y autorización por usuarios, el despliegue productivo, la auditoría individual de accesos, la evaluación formal de respuestas generadas, las métricas avanzadas como nDCG y una evaluación a gran escala con usuarios finales.

## 5.9. Resumen de la solución propuesta

La solución implementada se organiza como una arquitectura RAG modular con dos flujos diferenciados. El primero es un flujo offline de ingesta, limpieza, segmentación e indexación; el segundo es un flujo online de consulta, recuperación, construcción de contexto y generación de respuesta. Esta separación evita repetir tareas costosas durante cada pregunta y permite mantener artefactos auditables entre fases.

En el flujo offline, la entrada funcional del sistema son documentos PDF. Cada PDF se procesa desde la CLI principal, que calcula un hash SHA-256, consulta un registro de documentos para evitar reprocesados innecesarios y crea una carpeta de salida dentro de `outputs/`. La extracción se realiza página a página mediante OpenAI, usando como entrada una imagen de la página o un PDF de una sola página según la configuración. El resultado inicial se escribe en `document_raw.md`, una representación auditable que conserva metadatos y separación por páginas.

A partir del documento bruto, el sistema genera un Markdown canónico, `document_limpio.md`, mediante un prompt de estructuración documental. Esta fase busca reducir ruido visual, cabeceras, pies repetidos y fragmentación, sin convertir el documento en un resumen. La finalidad del documento limpio no es reemplazar al PDF como fuente legal, sino proporcionar una representación textual más adecuada para chunking e indexación. En paralelo, `document_metadata.json` conserva información de procedencia, ruta original, hash, número de páginas, estado de extracción, estado de limpieza, warnings y nivel de seguridad.

La siguiente fase divide el documento limpio en fragmentos mediante una estrategia de chunking semántico y jerárquico. El módulo interpreta encabezados Markdown, tablas, listas y patrones legales o de preguntas frecuentes. Cada chunk conserva `chunk_id`, `document_id`, `source_file`, `file_hash_sha256`, `pages`, `section_path`, `content`, `content_for_embedding`, `content_for_bm25`, nivel de seguridad, recuentos de tamaño y la marca `should_index`. Esta estructura permite que las fases de indexación trabajen sobre unidades recuperables sin perder trazabilidad.

Para recuperación léxica, el sistema construye un índice BM25 local a partir de `chunks.json`, usando principalmente `content_for_bm25`. Este campo incorpora el contenido del chunk junto con información contextual como el documento y la ruta de sección. El índice se persiste en `data/indexes/bm25/` junto con configuración, chunks indexados y estadísticas.

Para recuperación semántica, el sistema genera embeddings con OpenAI sobre `content_for_embedding` y los almacena en una colección Chroma persistente en `data/indexes/chroma/`. Los artefactos observados indican una colección `rag_chunks_openai`, modelo `text-embedding-3-large`, 3072 dimensiones y 2913 chunks indexados en el estado local inspeccionado. Estos valores describen el estado del repositorio analizado, no una garantía permanente del sistema.

En el flujo online, una consulta del usuario se envía al recuperador híbrido. Este carga el índice BM25 y la base Chroma, ejecuta recuperación léxica y vectorial y combina los rankings mediante Reciprocal Rank Fusion. La fusión se realiza por `chunk_id`, evitando sumar directamente puntuaciones de naturaleza distinta. El resultado conserva campos de trazabilidad y un bloque `fusion` con rangos y puntuaciones de cada recuperador.

Cuando el reranking está habilitado, los candidatos fusionados se reordenan mediante un reranker local BGE basado en FlagEmbedding. Esta fase reevalúa cada par consulta-fragmento y añade campos de trazabilidad como reranker_score, rrf_score, bm25_rank, embedding_rank y rerank. Las pruebas realizadas muestran que esta etapa mejora de forma significativa la relevancia de los fragmentos recuperados, al priorizar aquellos que responden con mayor precisión a la consulta antes de construir el contexto final.

El sistema aplica filtros por metadatos antes y después de la fusión cuando procede. Los filtros soportados incluyen `document_id`, `source_file`, `chunking_version` y nivel de seguridad. El parámetro `max_security_level` permite excluir chunks cuyo `security_level_id` supere el nivel permitido. Esta funcionalidad debe entenderse como filtrado técnico por metadatos, no como autenticación ni autorización completa.

Una vez seleccionados los fragmentos, el módulo de generación construye un contexto evidencial con fuentes numeradas `[S1]`, `[S2]`, etc. Cada fuente conserva el identificador de chunk, documento, fichero, páginas si existen, ruta de sección, rango y puntuación. El generador llama a Ollama mediante `/api/chat` y utiliza un prompt que instruye al modelo para responder en español, basándose exclusivamente en el contexto proporcionado y citando las fuentes. Si no hay contexto suficiente, devuelve un mensaje de falta de evidencia en lugar de forzar una respuesta.

La solución puede utilizarse desde la línea de comandos para procesar documentos, generar chunks, construir índices, buscar, comparar modos de recuperación, ejecutar batches, evaluar datasets si existen y generar respuestas. Además, incluye una interfaz web local basada en `ThreadingHTTPServer`, HTML, CSS y JavaScript nativo. Esta interfaz expone un endpoint `/api/answer`, muestra respuesta, fuentes y chunks recuperados, y puede publicarse temporalmente con ngrok.

La validación disponible se apoya en tests unitarios con `unittest`, fakes y mocks para evitar llamadas reales a OpenAI, Ollama o modelos pesados en la mayoría de casos. También existen diagnósticos de retrieval con hit@k y MRR cuando se proporciona un dataset con ground truth. Sin embargo, no se han localizado resultados persistidos de evaluación formal, dataset versionado, evaluación automática de factualidad, pruebas de carga ni pruebas de seguridad completas.

\[Figura pendiente: flujo offline desde PDF hasta índices BM25 y Chroma; fuente prevista: `docs/00_mapa_y_trazabilidad_del_proyecto.md` y `docs/08_decisiones_tecnicas_y_limitaciones.md`, apartado 5.11\]

\[Figura pendiente: flujo online desde consulta hasta respuesta con fuentes; fuente prevista: `src/retrieval/hybrid/retriever.py` y `src/generation/ollama/context.py`, apartado 5.11\]

\[Tabla pendiente: artefactos principales por fase y módulos consumidores; fuente prevista: `docs/00_mapa_y_trazabilidad_del_proyecto.md`, apartado 5.15\]

## 5.10. Planificación y seguimiento

El desarrollo del proyecto se organizó mediante una estrategia iterativa e incremental, basada en una arquitectura modular en *pipeline*. Cada fase tiene una responsabilidad concreta, consume artefactos definidos generados por etapas anteriores y produce resultados persistentes reutilizables por los módulos posteriores. Este diseño permitió desarrollar, validar y mejorar componentes de forma aislada, sin necesidad de repetir todo el proceso ante un cambio localizado.

La planificación se estructuró en torno a las fases principales del sistema: procesamiento documental, generación de fragmentos, construcción de índices, recuperación híbrida, generación de respuestas, interfaz de usuario y validación. La relación entre estas fases se representa mediante la siguiente secuencia técnica:

```text
PDFs de entrada
    ↓
Extracción y limpieza documental
    ↓
Documentos estructurados y metadatos
    ↓
Chunking semántico jerárquico
    ↓
Índices BM25 y vectorial
    ↓
Recuperación híbrida mediante RRF
    ↓
Reranking de candidatos
    ↓
Generación de respuesta con LLM
    ↓
Interfaz web y acceso remoto mediante ngrok
```

La modularidad del sistema se apoya en contratos de entrada y salida entre etapas. Por ejemplo, la extracción y limpieza generan los archivos `document_raw.md`, `document_limpio.md` y `document_metadata.json`; posteriormente, la fase de segmentación produce `chunks.json`, que constituye la entrada de los índices BM25 y vectorial. A partir de estos índices se ejecuta la recuperación híbrida, cuyos resultados alimentan el módulo de generación de respuestas.

Este planteamiento permite que una mejora en una fase afecte únicamente a los módulos dependientes. Así, un cambio en la estrategia de *chunking* requiere regenerar los fragmentos y reconstruir los índices, pero no obliga a repetir la extracción de los documentos PDF originales. Del mismo modo, una modificación en el reranker o en la generación puede validarse sobre los resultados ya recuperados, sin alterar las fases documentales previas.

La siguiente tabla recoge la planificación por fases, los principales entregables y el estado alcanzado durante el desarrollo. Las fechas concretas y la comparación temporal entre lo previsto y lo ejecutado deben completarse a partir del registro personal de trabajo del autor.

| Fase                             | Actividades principales                                                                              | Entregables                                                       | Periodo previsto   | Periodo real       | Estado final               |
| -------------------------------- | ---------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ------------------ | ------------------ | -------------------------- |
| Análisis y diseño                | Definición de objetivos, arquitectura, flujo de datos y tecnologías                                  | Diseño inicial del *pipeline* y estructura del proyecto           | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Extracción y limpieza documental | Procesamiento de PDFs, extracción de contenido, limpieza, estructuración y generación de metadatos   | `document_raw.md`, `document_limpio.md`, `document_metadata.json` | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Segmentación documental          | División jerárquica del contenido, generación de metadatos y preparación de textos para recuperación | `chunks.json`                                                     | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Indexación léxica y vectorial    | Construcción del índice BM25 y generación de embeddings en Chroma                                    | Índice BM25 e índice vectorial persistente                        | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Recuperación híbrida             | Integración de BM25 y embeddings mediante *Reciprocal Rank Fusion*                                   | Resultados fusionados y trazabilidad de recuperación              | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Reranking y filtrado             | Reordenación de candidatos mediante BGE reranker y filtrado por metadatos                            | Fragmentos finales ordenados por relevancia                       | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Generación de respuestas         | Construcción de contexto, incorporación de fuentes y consulta al modelo local mediante Ollama        | Respuestas fundamentadas en fragmentos recuperados                | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Interfaz web y exposición remota | Desarrollo de interfaz de consulta y túnel HTTPS mediante ngrok                                      | Interfaz web local y acceso remoto temporal                       | [Fecha inicio–fin] | [Fecha inicio–fin] | Completada                 |
| Validación y documentación       | Pruebas unitarias, diagnósticos, evaluación de recuperación y documentación técnica                  | Tests, scripts de evaluación y documentación del proyecto         | [Fecha inicio–fin] | [Fecha inicio–fin] | En desarrollo / completada |

El seguimiento del proyecto se realizó mediante la ejecución progresiva de cada módulo, la inspección de los artefactos generados y la realización de pruebas unitarias sobre los componentes principales. El repositorio incluye pruebas para el *chunking*, la recuperación híbrida, la generación mediante Ollama, la interfaz web y la integración con ngrok, así como herramientas de diagnóstico y evaluación de métricas como *hit@k* y *MRR* cuando se dispone de un conjunto de consultas de referencia.

Como resultado, se alcanzó un sistema funcional capaz de procesar documentos PDF, generar fragmentos estructurados, construir índices léxicos y vectoriales, recuperar evidencia mediante una estrategia híbrida, reordenar candidatos y generar respuestas fundamentadas en el contexto recuperado. En el estado final inspeccionado, los índices persistidos contienen 2913 fragmentos procesados.

La planificación inicial se ajustó durante el desarrollo para incorporar mejoras identificadas durante las pruebas, especialmente la recuperación híbrida mediante RRF, el reranking local, los filtros de seguridad basados en metadatos y la interfaz web con acceso remoto temporal. Estas ampliaciones incrementaron el alcance del sistema, pero pudieron integrarse sin alterar la estructura general gracias al desacoplamiento entre módulos y al uso de artefactos intermedios persistentes.

A continuación, debe incorporarse una figura con un cronograma o diagrama de Gantt que represente la planificación prevista y la ejecución real del proyecto. Esta comparación permitirá identificar las fases que requirieron mayor esfuerzo de desarrollo y aquellas que se ampliaron debido a la incorporación de funcionalidades adicionales.

\[Figura pendiente: cronograma o diagrama de Gantt con planificación prevista y ejecución real.\]

## 5.11. Arquitectura

### 5.11.1. Visión general de la arquitectura

La solución desarrollada se articula como un sistema RAG documental híbrido orientado a la consulta de documentación corporativa en formato PDF mediante lenguaje natural. Su finalidad es transformar documentos estáticos en una base de conocimiento recuperable, localizar los fragmentos más relevantes para una consulta y generar respuestas fundamentadas en la evidencia documental obtenida.

La arquitectura se ha diseñado siguiendo un enfoque modular y desacoplado. Cada etapa recibe artefactos con una estructura definida, realiza una responsabilidad concreta y genera salidas persistentes que pueden reutilizarse en fases posteriores. Esta organización facilita la mantenibilidad del sistema y permite introducir mejoras en componentes específicos sin necesidad de repetir todo el procesamiento documental.

El sistema se divide en dos flujos principales:

* El flujo *offline* prepara la base de conocimiento: procesa los PDFs, extrae y limpia el contenido, genera fragmentos estructurados e construye los índices de recuperación.
* El flujo *online* responde a las consultas de usuario: recupera candidatos desde los índices, fusiona y reordena los resultados, construye un contexto evidencial y genera una respuesta mediante un modelo de lenguaje local servido con Ollama.

La arquitectura cubre el procesamiento documental, la indexación léxica y vectorial, la recuperación híbrida, el reranking, la generación de respuestas y la interacción mediante línea de comandos o interfaz web local. No se pretende que constituya una plataforma documental corporativa completa ni un sistema multiusuario de producción. En particular, no incorpora autenticación de usuarios, gestión de permisos por identidad, sincronización automática con fuentes corporativas externas, alta disponibilidad ni monitorización operativa.

### 5.11.2. Flujo offline de procesamiento e indexación

El flujo *offline* tiene como objetivo convertir los documentos PDF de entrada en una base de conocimiento preparada para la recuperación. Los documentos se localizan en la carpeta `PDFs/` o se indican explícitamente mediante la interfaz de línea de comandos. A partir de ellos se generan artefactos persistentes en `outputs/` y en los directorios de índices situados en `data/indexes/`.

La extracción documental combina PyMuPDF con servicios de OpenAI para obtener una representación textual estructurada del contenido. Este proceso genera un archivo `document_raw.md`, que conserva el contenido extraído y permite revisar la calidad de la conversión desde el documento original.

Posteriormente, la fase de limpieza y normalización produce el archivo `document_limpio.md`. Este documento constituye una versión estructurada y preparada para el proceso de segmentación, en la que se preserva la organización semántica del contenido y se reduce el ruido documental que podría afectar a la recuperación posterior.

De forma complementaria, el sistema genera un archivo `document_metadata.json` que recoge información de trazabilidad, como el identificador del documento, su hash, el estado de procesamiento y el nivel de seguridad asignado. El uso de hashes permite identificar documentos ya procesados y evita repetir operaciones cuando no se han producido cambios relevantes en la fuente.

La fase de *chunking* recibe el documento limpio y sus metadatos para generar `chunks.json`. Este archivo contiene unidades recuperables con identificador propio, contenido, ruta jerárquica de sección, información de páginas cuando está disponible, nivel de seguridad y textos especializados para los mecanismos de recuperación léxica y vectorial.

A partir de los *chunks* se construyen dos índices independientes:

* Un índice BM25, basado en la representación textual `content_for_bm25`, orientado a recuperar coincidencias léxicas y terminología específica del dominio corporativo.
* Un índice vectorial persistente en Chroma, construido a partir de `content_for_embedding` y embeddings generados mediante OpenAI, orientado a recuperar fragmentos semánticamente relacionados con la consulta.

La separación entre ambos índices permite aplicar estrategias de recuperación complementarias. BM25 resulta especialmente útil cuando la consulta contiene términos técnicos, nombres propios o expresiones concretas, mientras que la búsqueda vectorial mejora la recuperación cuando existe equivalencia semántica entre la pregunta y el contenido documental aunque no coincidan literalmente las mismas palabras.

| Fase                      | Entrada principal                             | Salida principal             | Finalidad                                                         |
| ------------------------- | --------------------------------------------- | ---------------------------- | ----------------------------------------------------------------- |
| Localización documental   | Carpeta `PDFs/` o ruta PDF                    | Documento a procesar         | Identificar la fuente documental de entrada.                      |
| Extracción                | PDF, configuración y prompts                  | `document_raw.md`            | Obtener una representación textual auditable del documento.       |
| Limpieza y estructuración | Markdown bruto y configuración de limpieza    | `document_limpio.md`         | Preparar un contenido coherente y estructurado para segmentación. |
| Metadatos y registro      | Documento, hash y resultados de procesamiento | `document_metadata.json`     | Mantener trazabilidad, estado y nivel de seguridad documental.    |
| Segmentación              | Documento limpio y metadatos                  | `chunks.json`                | Generar unidades recuperables con contexto y metadatos.           |
| Indexación BM25           | `content_for_bm25`                            | Índice léxico persistente    | Permitir recuperación basada en términos.                         |
| Indexación vectorial      | `content_for_embedding`                       | Colección Chroma persistente | Permitir recuperación basada en similitud semántica.              |

### 5.11.3. Flujo online de consulta y generación

El flujo *online* comienza cuando el usuario formula una pregunta desde la CLI, el chat interactivo o la interfaz web local. La consulta se procesa mediante el componente `HybridRetriever`, que coordina la recuperación léxica en BM25 y la recuperación semántica sobre la colección vectorial de Chroma.

Cada recuperador genera una lista ordenada de candidatos con información sobre el fragmento, la posición obtenida en el ranking, la puntuación calculada y sus metadatos documentales. Dado que las puntuaciones de BM25 y de similitud vectorial no son directamente comparables, el sistema no las combina mediante una suma directa. En su lugar, fusiona ambos rankings mediante *Reciprocal Rank Fusion* (RRF), agrupando los resultados por `chunk_id`.

Tras la fusión, el sistema puede aplicar filtros basados en metadatos, como el documento de origen, la ruta de sección o el nivel máximo de seguridad permitido. Este mecanismo permite restringir técnicamente los resultados recuperados según la clasificación documental disponible. No obstante, debe diferenciarse de un sistema completo de autenticación y autorización por usuario, que queda fuera del alcance de la implementación.

Cuando el reranking está habilitado, los candidatos obtenidos mediante RRF se reordenan con un reranker BGE basado en FlagEmbedding. Este componente evalúa conjuntamente la consulta y el contenido de cada fragmento, proporcionando una estimación de relevancia más precisa para priorizar los textos que mejor responden a la necesidad informativa del usuario.

Los fragmentos finales se transforman en un contexto evidencial mediante la función `build_evidence_context()`. Cada fuente se identifica con marcadores como `[S1]`, `[S2]` o `[S3]`, e incorpora información de trazabilidad relativa al documento, las páginas, la sección y el identificador del *chunk*. Este contexto se envía al módulo de generación, que utiliza Ollama mediante el endpoint `/api/chat`.

El generador construye una respuesta fundamentada exclusivamente en las fuentes recuperadas. Cuando el sistema no dispone de evidencia suficiente, devuelve una respuesta de contexto insuficiente en lugar de solicitar al modelo que complete la información mediante conocimiento no documentado.

### 5.11.4. Componentes principales

| Componente               | Responsabilidad                                                                                               |
| ------------------------ | ------------------------------------------------------------------------------------------------------------- |
| CLI principal            | Orquestar el procesamiento documental, la indexación, las consultas y las tareas de evaluación.               |
| Configuración global     | Cargar rutas, modelos, credenciales, parámetros de recuperación y valores definidos en `.env`.                |
| Extracción documental    | Transformar PDFs en contenido Markdown estructurado y revisable.                                              |
| Limpieza documental      | Normalizar el contenido extraído y conservar una estructura semántica adecuada para recuperación.             |
| Gestión de metadatos     | Mantener identificadores, hashes, estados de procesamiento y niveles de seguridad.                            |
| Chunking                 | Dividir los documentos en fragmentos recuperables con contexto y trazabilidad.                                |
| Índice BM25              | Proporcionar recuperación léxica sobre los fragmentos generados.                                              |
| Embeddings y Chroma      | Generar y persistir representaciones vectoriales para recuperación semántica.                                 |
| Recuperador híbrido      | Coordinar BM25, Chroma, filtros de metadatos y selección inicial de candidatos.                               |
| Fusión RRF               | Combinar rankings heterogéneos sin mezclar directamente puntuaciones incompatibles.                           |
| Reranker BGE             | Reordenar los candidatos según la relevancia conjunta entre consulta y fragmento.                             |
| Generación con Ollama    | Construir respuestas fundamentadas en el contexto recuperado.                                                 |
| Interfaz web             | Permitir consultas desde un navegador y mostrar respuestas, fuentes y diagnósticos.                           |
| Integración con ngrok    | Exponer temporalmente la interfaz local mediante una URL HTTPS pública para demostraciones y pruebas remotas. |
| Validación y diagnóstico | Ejecutar pruebas unitarias, diagnósticos y métricas de recuperación cuando existe un conjunto de referencia.  |

### 5.11.5. Persistencia y contratos entre fases

La persistencia de artefactos constituye uno de los elementos centrales de la arquitectura. Cada documento procesado dispone de una carpeta propia en `outputs/<documento>/`, donde se almacenan los archivos generados durante las fases de extracción, limpieza y segmentación.

Los principales artefactos son los siguientes:

| Artefacto                | Propósito                                                                             |
| ------------------------ | ------------------------------------------------------------------------------------- |
| `document_raw.md`        | Conserva el contenido extraído del PDF antes de la limpieza y estructuración final.   |
| `document_limpio.md`     | Proporciona el contenido estructurado que se utiliza como entrada para el *chunking*. |
| `document_metadata.json` | Recoge trazabilidad, hash, estado de procesamiento y clasificación de seguridad.      |
| `chunks.json`            | Contiene los fragmentos recuperables y sus metadatos asociados.                       |
| Índice BM25              | Almacena la representación léxica de los *chunks* para recuperación por términos.     |
| Colección Chroma         | Almacena vectores, contenido y metadatos para recuperación semántica.                 |

Estos artefactos actúan como contratos entre módulos. Por ejemplo, cualquier modificación en la estrategia de segmentación obliga a regenerar `chunks.json` y reconstruir los índices posteriores, pero no requiere repetir la extracción desde los PDFs originales. De manera equivalente, una modificación en el reranker o en el modelo de generación puede evaluarse utilizando los resultados de recuperación existentes, sin alterar el procesamiento documental previo.

Esta separación mejora la eficiencia del desarrollo, facilita la depuración y permite identificar con mayor precisión el origen de posibles errores o degradaciones de calidad en la respuesta final.

### 5.11.6. Interfaz y exposición remota

El sistema puede utilizarse desde la línea de comandos, mediante un chat interactivo o a través de una interfaz web local. La interfaz expone el endpoint `/api/answer`, que recibe la pregunta del usuario y devuelve la respuesta generada, las fuentes utilizadas, los fragmentos recuperados y datos de diagnóstico asociados a la recuperación.

Como complemento, el módulo de ngrok permite crear un túnel HTTPS temporal hacia la interfaz local. Esta funcionalidad facilita la demostración del sistema desde otros dispositivos o redes sin necesidad de desplegar una infraestructura pública propia. No obstante, su propósito es experimental y demostrativo; no debe considerarse un mecanismo de despliegue productivo ni una solución de control de acceso.

### 5.11.7. Diagrama arquitectónico

[Figura pendiente: arquitectura general del sistema RAG, incluyendo flujo offline y online. Fuente: módulos y artefactos verificados en el repositorio. Archivo fuente: docs/tfg/figures/arquitectura_rag_general.mmd]

La Figura X representa la arquitectura general del sistema y diferencia los flujos *offline* y *online*.

```text
FLUJO OFFLINE

PDFs
  │
  ▼
Extracción y limpieza documental
  │
  ├── document_raw.md
  ├── document_limpio.md
  └── document_metadata.json
  │
  ▼
Chunking semántico y metadatos
  │
  └── chunks.json
  │
  ├──────────────────────────────┐
  ▼                              ▼
Índice BM25                 Embeddings OpenAI
  │                              │
  ▼                              ▼
Recuperación léxica         Chroma persistente


FLUJO ONLINE

Pregunta del usuario
  │
  ▼
BM25 + recuperación vectorial
  │
  ▼
Fusión mediante RRF
  │
  ▼
Filtros de metadatos y seguridad
  │
  ▼
Reranking BGE
  │
  ▼
Construcción de contexto con fuentes [S1], [S2]...
  │
  ▼
Generación mediante Ollama
  │
  ▼
CLI / chat interactivo / interfaz web / ngrok
```

## 5.12. Tecnologías e integración de productos de terceros

El sistema desarrollado combina lógica propia, bibliotecas de código abierto y servicios externos para implementar un sistema RAG documental. La selección tecnológica se realizó según las necesidades de cada fase: procesamiento de documentos PDF, preparación de fragmentos, indexación, recuperación híbrida, generación de respuestas e interacción con el usuario.

Este apartado no pretende enumerar todas las dependencias del proyecto, sino justificar los componentes que influyen de forma relevante en su arquitectura, rendimiento, mantenibilidad y capacidad de recuperación.

### 5.12.1. Entorno de desarrollo, configuración y ejecución

El proyecto se implementó en Python por la disponibilidad de bibliotecas consolidadas para procesamiento documental, integración con servicios de inteligencia artificial, recuperación de información, bases de datos vectoriales y automatización de flujos de trabajo.

Python se emplea en todas las fases del sistema: extracción y limpieza documental, *chunking*, indexación, recuperación híbrida, reranking, generación, interfaz web y pruebas. Las dependencias se declaran en `requirements.txt`, lo que facilita reproducir el entorno de ejecución en otros equipos.

La configuración se gestiona mediante variables de entorno cargadas desde `.env` con `python-dotenv`. Este mecanismo permite separar del código fuente las claves de acceso, rutas, modelos y parámetros de recuperación. De este modo, la reproducción del sistema depende de mantener alineados el repositorio, las dependencias y la configuración del entorno.

Las operaciones principales se exponen mediante comandos de línea basados en `argparse`, permitiendo ejecutar de forma independiente el procesamiento documental, la indexación, la búsqueda híbrida o la interfaz web. La biblioteca `rich` se emplea únicamente para mejorar la legibilidad de los mensajes y diagnósticos mostrados en terminal.

### 5.12.2. Procesamiento documental y representación intermedia

La entrada principal del sistema está formada por documentos PDF corporativos con estructuras y contenidos diversos. Para su procesamiento se utiliza PyMuPDF, importada como `fitz`, mediante el módulo `src/extraccion_limpieza/pdf_utils.py`.

PyMuPDF se seleccionó porque permite acceder al contenido página a página, obtener información estructural del documento y renderizar páginas como imágenes cuando el proceso de extracción lo requiere. Estas capacidades resultan adecuadas para documentos con texto, tablas, formularios, encabezados o elementos visuales cuya interpretación no puede depender únicamente de una extracción textual simple.

La extracción y limpieza semántica se realizan mediante la API de OpenAI, integrada a través del SDK `openai`. Esta decisión se basa en la necesidad de tratar documentos con estructuras variables y contenido visual, para los que un enfoque exclusivamente basado en reglas locales puede resultar insuficiente. El sistema puede enviar páginas individuales o representaciones visuales acompañadas de instrucciones específicas almacenadas en `prompts/`.

Las respuestas producidas durante estas fases se validan mediante modelos definidos con Pydantic. Esta biblioteca permite comprobar que las estructuras generadas para extracción, limpieza, metadatos y configuración cumplen el formato esperado antes de que sean utilizadas por las fases posteriores. Asimismo, `tenacity` aplica reintentos ante errores transitorios de red o disponibilidad en las llamadas a servicios externos.

El resultado se conserva en Markdown estructurado. El archivo `document_raw.md` mantiene una representación inicial del contenido extraído, mientras que `document_limpio.md` contiene la versión preparada para la segmentación. Esta representación intermedia desacopla el PDF original de las fases posteriores, facilita la revisión de la extracción y permite reutilizar una estructura textual estable para el *chunking* e indexación.

No obstante, la calidad del resultado depende de la extracción y de las instrucciones empleadas. Por ello, este proceso no elimina la necesidad de revisión humana cuando se procesen documentos especialmente sensibles o de alta criticidad.

### 5.12.3. Segmentación, indexación y recuperación de información

La segmentación se implementa mediante lógica propia en `src/chunking/chunker.py`. El proceso analiza la estructura Markdown, incluyendo encabezados, rutas de sección, listas, tablas y patrones documentales, para generar los fragmentos almacenados en `chunks.json`.

Se optó por reglas jerárquicas y heurísticas en lugar de un modelo neuronal para definir los límites de los fragmentos. Esta decisión reduce el coste de procesamiento, permite controlar explícitamente los criterios de segmentación y facilita mantener la trazabilidad entre cada *chunk* y la estructura documental de la que procede. Como contrapartida, la calidad de los fragmentos depende de la calidad del Markdown limpio y del mantenimiento de las reglas implementadas.

La recuperación léxica se basa en BM25 mediante `rank-bm25` y su implementación `BM25Okapi`. El índice se construye a partir de `content_for_bm25` y se persiste en `data/indexes/bm25/`. BM25 resulta especialmente adecuado para recuperar códigos, referencias exactas, cláusulas, nombres propios, denominaciones internas y terminología específica, aunque presenta limitaciones cuando la consulta utiliza un vocabulario diferente al del documento.

La recuperación semántica utiliza embeddings generados mediante la API de OpenAI y almacenados en ChromaDB. La configuración empleada utiliza `text-embedding-3-large`, con vectores de 3072 dimensiones. La elección de este modelo prioriza la calidad de la representación semántica en un corpus de tamaño moderado, donde el coste de indexación resulta asumible frente al valor de recuperar consultas reformuladas, conceptuales o expresadas con vocabulario diferente.

ChromaDB se utiliza como base vectorial persistente mediante `chromadb.PersistentClient`. Se seleccionó por su adecuación a una ejecución local, la posibilidad de persistir vectores y metadatos sin desplegar infraestructura adicional, y su integración directa con el entorno Python. Esta decisión permite concentrar el desarrollo propio en la preparación de los datos, los filtros, la recuperación híbrida y la evaluación, en lugar de implementar una solución vectorial desde cero. Como consecuencia, cualquier cambio en el modelo de embeddings, sus dimensiones o el contenido indexado requiere reconstruir la colección vectorial.

Durante la consulta, OpenAI también interviene para generar el embedding de la pregunta del usuario antes de realizar la búsqueda vectorial. Por tanto, aunque la generación final se ejecuta localmente mediante Ollama, la consulta semántica requiere acceso al servicio de embeddings configurado.

La recuperación híbrida combina los resultados de BM25 y ChromaDB mediante *Reciprocal Rank Fusion* (RRF), implementado dentro del proyecto. RRF se seleccionó porque permite fusionar rankings procedentes de recuperadores con escalas de puntuación diferentes, sin asumir que sus valores sean directamente comparables. La combinación aprovecha la precisión léxica de BM25 y la capacidad semántica de los embeddings, aunque solo puede reordenar candidatos recuperados previamente por alguno de los dos métodos.

Tras la fusión, los resultados pueden reordenarse mediante `BAAI/bge-reranker-v2-m3`, integrado a través de FlagEmbedding. Este modelo se seleccionó por su capacidad multilingüe, su posibilidad de ejecución local y su equilibrio entre precisión y recursos requeridos. El reranker evalúa cada par consulta-fragmento para estimar su relevancia con mayor precisión. En la configuración evaluada, esta etapa mejoró la posición de las evidencias relevantes, como se analiza en el apartado de pruebas. Su uso implica, no obstante, descarga de modelos, mayor consumo de memoria y una latencia adicional asociada a PyTorch, `transformers` y los recursos disponibles en el equipo.

### 5.12.4. Generación de respuestas y servicios externos

OpenAI constituye el principal servicio externo empleado durante la extracción, limpieza documental, indexación semántica y generación del embedding de las consultas. Esta integración facilita procesar documentos complejos y obtener representaciones vectoriales de alta calidad, pero requiere credenciales, conectividad y consideración de las políticas de privacidad aplicables a la documentación procesada.

La generación final de respuestas se realiza mediante Ollama. El módulo `src/generation/ollama/client.py` se comunica con su endpoint `/api/chat` y envía la pregunta junto con el contexto evidencial recuperado.

Ollama se seleccionó para desacoplar la generación final del proveedor utilizado para embeddings y permitir la utilización de modelos locales configurables. Durante la generación no se envía el contexto documental a un servicio externo: el modelo local recibe únicamente los fragmentos recuperados por el pipeline. Esta decisión aporta mayor control operativo, aunque el rendimiento depende del modelo elegido y de los recursos de CPU o GPU disponibles.

El modelo utilizado y la dirección del servicio se configuran mediante `.env`. La ejecución requiere que Ollama esté activo y que el modelo seleccionado se encuentre descargado localmente.

### 5.12.5. Interfaz web y exposición temporal

La interfaz web se implementa mediante HTML, CSS y JavaScript nativo, sin incorporar un framework web adicional. El backend utiliza `ThreadingHTTPServer`, incluido en la biblioteca estándar de Python, para servir los recursos estáticos y gestionar las solicitudes al endpoint `/api/answer`.

La elección de una interfaz ligera se ajusta al alcance del proyecto, centrado en ejecución local y demostración funcional. Permite mostrar la respuesta generada, las fuentes utilizadas, los fragmentos recuperados y determinada información de diagnóstico sin introducir dependencias adicionales.

Aunque el servidor HTTP permite atender solicitudes, el pipeline de recuperación y generación se ejecuta de forma secuencial en la versión actual. Por tanto, la aplicación no ofrece procesamiento concurrente de consultas ni soporte multiusuario.

La integración opcional con ngrok permite exponer temporalmente la interfaz local mediante una URL HTTPS. El módulo `src/retrieval/hybrid/ngrok.py` inicia el binario de ngrok como proceso externo y consulta su API local para obtener la dirección pública generada. Esta solución facilita demostraciones desde otros dispositivos sin desplegar infraestructura propia, pero requiere que ngrok esté instalado y autenticado mediante `NGROK_AUTHTOKEN`.

Dado que la aplicación no incorpora autenticación ni control de acceso, esta funcionalidad debe utilizarse únicamente para pruebas controladas y no para exponer documentación corporativa sensible.

### 5.12.6. Resumen de tecnologías y criterios de selección

| Tecnología o producto                         | Papel en el sistema                                           | Criterio principal de selección                                                                     |
| --------------------------------------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| Python                                        | Implementación de todas las fases del pipeline.               | Ecosistema amplio para procesamiento documental, IA y recuperación de información.                  |
| PyMuPDF (`fitz`)                              | Lectura, análisis y renderizado de páginas PDF.               | Permite procesamiento página a página y tratamiento de contenido visual.                            |
| OpenAI API                                    | Extracción, limpieza y generación de embeddings.              | Capacidad para procesar contenido complejo y generar representaciones semánticas de calidad.        |
| Pydantic y Tenacity                           | Validación estructural y reintentos ante fallos transitorios. | Refuerzan la robustez de la integración con servicios y módulos externos.                           |
| `rank-bm25`                                   | Recuperación léxica mediante BM25.                            | Adecuado para terminología exacta, códigos y referencias documentales.                              |
| `text-embedding-3-large`                      | Generación de vectores para chunks y consultas.               | Prioriza calidad semántica en un corpus de tamaño moderado.                                         |
| ChromaDB                                      | Persistencia y búsqueda vectorial local.                      | Reduce la infraestructura necesaria y conserva metadatos junto con los vectores.                    |
| FlagEmbedding y `BAAI/bge-reranker-v2-m3`     | Reordenación local de candidatos.                             | Equilibrio entre relevancia, soporte multilingüe y control local de ejecución.                      |
| Ollama                                        | Generación local de respuestas.                               | Permite utilizar modelos configurables sin enviar el contexto de generación a un proveedor externo. |
| HTML, CSS, JavaScript y `ThreadingHTTPServer` | Interfaz web local y endpoint de consulta.                    | Solución ligera y suficiente para demostración y uso local.                                         |
| ngrok                                         | Exposición HTTPS temporal de la interfaz.                     | Facilita pruebas desde otros dispositivos sin desplegar infraestructura propia.                     |
| `unittest`                                    | Pruebas de módulos y contratos de datos.                      | Permite detectar regresiones sin depender siempre de servicios externos.                            |

## 5.13. Especificación y análisis de requisitos

### 5.13.1. Contexto y criterios de análisis

El proyecto tiene como objetivo facilitar la consulta de documentación corporativa en formato PDF mediante preguntas formuladas en lenguaje natural. Para ello, el sistema debe localizar información relevante dentro del corpus documental, construir un contexto suficiente a partir de los fragmentos recuperados y generar respuestas fundamentadas en las evidencias disponibles.

Los requisitos se definieron a partir de las necesidades propias de un sistema RAG documental: procesar documentos PDF, extraer y estructurar su contenido, generar fragmentos reutilizables, recuperar información mediante mecanismos léxicos y semánticos, y presentar respuestas trazables. Estos requisitos se trasladan a los distintos componentes de la arquitectura desarrollada, desde el procesamiento inicial del corpus hasta la recuperación híbrida y la generación de la respuesta final.

Se distinguen requisitos funcionales, que describen las capacidades ofrecidas por el sistema, y requisitos no funcionales, relacionados con cualidades como modularidad, trazabilidad, configurabilidad, reproducibilidad, seguridad documental, usabilidad y rendimiento. Asimismo, se delimitan las restricciones técnicas y los elementos que quedan fuera del alcance de la solución desarrollada.

### 5.13.2. Requisitos funcionales

| ID    | Requisito                                          | Descripción                                                                                                                                                            | Prioridad | Aplicación en el sistema                                                                                                                                                                                                            |
| ----- | -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RF-01 | Procesamiento de documentos PDF                    | El sistema debe permitir procesar documentos PDF individuales o lotes de documentos para incorporarlos al corpus.                                                      | Alta      | El flujo permite ejecutar el procesamiento sobre documentos individuales o sobre conjuntos de archivos. Para cada documento se genera una salida independiente y se emplean huellas de contenido para controlar el reprocesamiento. |
| RF-02 | Extracción y conservación del contenido documental | El sistema debe extraer el contenido de los documentos y conservar una representación inicial que permita revisar el resultado del procesamiento.                      | Alta      | El proceso genera una versión inicial del contenido extraído antes de las fases posteriores de limpieza, estructuración y segmentación.                                                                                             |
| RF-03 | Limpieza y estructuración documental               | El contenido extraído debe transformarse en una representación estructurada y adecuada para su uso posterior en recuperación.                                          | Alta      | El sistema genera documentos Markdown limpios y organizados mediante secciones, preparados para la fase de chunking.                                                                                                                |
| RF-04 | Generación de metadatos y trazabilidad             | El sistema debe conservar información sobre la procedencia, identificador, páginas, estado de procesamiento y nivel de seguridad de cada documento y fragmento.        | Alta      | Los artefactos generados y los chunks incorporan identificadores y metadatos que permiten mantener la relación con el documento de origen y su procesamiento.                                                                       |
| RF-05 | Segmentación en fragmentos recuperables            | El sistema debe dividir los documentos en unidades de información adecuadas para recuperación, manteniendo el contexto y los metadatos disponibles.                    | Alta      | Se generan chunks que incluyen contenido, ruta de sección, identificadores y campos específicos para las fases de indexación y recuperación.                                                                                        |
| RF-06 | Indexación léxica                                  | El sistema debe construir un índice que permita recuperar información mediante coincidencias terminológicas relevantes.                                                | Alta      | Se utiliza un índice BM25 persistente construido a partir de los chunks procesados.                                                                                                                                                 |
| RF-07 | Indexación y recuperación semántica                | El sistema debe representar los fragmentos mediante embeddings y recuperar resultados relacionados semánticamente con la consulta.                                     | Alta      | Los embeddings se almacenan en una base vectorial persistente y se emplean para recuperar fragmentos similares desde el punto de vista semántico.                                                                                   |
| RF-08 | Recuperación híbrida                               | El sistema debe combinar resultados procedentes de recuperación léxica y semántica para mejorar la cobertura de consultas formuladas de diferentes maneras.            | Alta      | Los rankings generados por BM25 y la base vectorial se fusionan mediante una estrategia de combinación de resultados.                                                                                                               |
| RF-09 | Reordenación de resultados                         | El sistema debe poder priorizar los fragmentos más relevantes entre los candidatos recuperados antes de construir el contexto final.                                   | Media     | El reranking puede activarse de forma configurable para reordenar los candidatos recuperados antes de seleccionar las evidencias finales.                                                                                           |
| RF-10 | Filtrado de resultados mediante metadatos          | El sistema debe permitir restringir la recuperación según atributos documentales, como el documento de origen, fichero, versión de procesamiento o nivel de seguridad. | Alta      | La recuperación incorpora filtros sobre los metadatos almacenados en los chunks, permitiendo acotar los resultados según los atributos documentales disponibles.                                                                    |
| RF-11 | Construcción de contexto evidencial                | El sistema debe transformar los resultados recuperados en un contexto estructurado que permita identificar los fragmentos utilizados durante la generación.            | Alta      | El contexto conserva referencias a los chunks, documentos, secciones y páginas cuando esta información está disponible.                                                                                                             |
| RF-12 | Generación de respuestas fundamentadas             | El sistema debe orientar la generación de respuestas para que se base en el contexto recuperado y reconozca situaciones de evidencia insuficiente.                     | Alta      | El generador recibe exclusivamente el contexto preparado por la fase de recuperación y utiliza instrucciones específicas para fundamentar la respuesta y citar las fuentes empleadas.                                               |
| RF-13 | Interfaz de operación y consulta                   | El sistema debe permitir ejecutar las principales fases mediante línea de comandos y realizar consultas desde una interfaz web local.                                  | Media     | La CLI permite procesar, indexar, buscar y evaluar. La interfaz web permite realizar consultas desde un navegador.                                                                                                                  |
| RF-14 | Regeneración de artefactos e índices               | El sistema debe permitir reconstruir los índices cuando cambien los documentos, los chunks, los campos indexables o la configuración de embeddings.                    | Alta      | La reconstrucción de los índices se realiza mediante comandos específicos destinados a regenerar las estructuras de recuperación cuando se modifica el corpus o la configuración relevante.                                         |
| RF-15 | Evaluación y diagnóstico de la recuperación        | El sistema debe proporcionar mecanismos para inspeccionar resultados y calcular métricas de recuperación cuando se disponga de preguntas y respuestas de referencia.   | Media     | El proyecto incorpora utilidades de diagnóstico y métricas como hit@k y MRR, que pueden aplicarse a conjuntos de consultas de evaluación definidos para el corpus.                                                                  |

### 5.13.3. Requisitos no funcionales

| ID     | Requisito                           | Descripción                                                                                                                                                          | Aplicación y alcance                                                                                                                                                                                                                                          |
| ------ | ----------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RNF-01 | Modularidad                         | El sistema debe organizarse en módulos diferenciados para facilitar la evolución independiente de las fases de procesamiento, indexación, recuperación y generación. | La arquitectura se divide en módulos de extracción y limpieza, chunking, indexación, recuperación híbrida, generación e interfaz de consulta.                                                                                                                 |
| RNF-02 | Mantenibilidad                      | Los artefactos generados entre fases deben mantener contratos claros que permitan modificar componentes sin alterar innecesariamente el resto del sistema.           | Las fases intercambian artefactos persistidos con estructuras definidas, lo que permite intervenir sobre componentes concretos sin rediseñar el flujo completo.                                                                                               |
| RNF-03 | Trazabilidad                        | El usuario debe poder identificar las evidencias documentales que sustentan una respuesta generada.                                                                  | Los resultados recuperados conservan referencias a los documentos y fragmentos de origen, que se trasladan a las fuentes mostradas en la respuesta.                                                                                                           |
| RNF-04 | Configurabilidad                    | Los parámetros relevantes del sistema deben poder ajustarse sin modificar la lógica principal del código.                                                            | Se pueden configurar rutas, modelos, tamaño de contexto, parámetros de recuperación, reranking y otros valores mediante configuración externa y argumentos de ejecución.                                                                                      |
| RNF-05 | Reproducibilidad local              | El sistema debe poder ejecutarse de forma reproducible en un entorno local una vez instaladas las dependencias y configuradas las credenciales necesarias.           | El proyecto dispone de comandos, configuraciones y artefactos persistidos que permiten repetir el flujo de trabajo. Algunas fases requieren servicios, modelos o binarios externos previamente instalados y configurados.                                     |
| RNF-06 | Fiabilidad de las respuestas        | El sistema debe reducir la generación de información no respaldada por la documentación recuperada.                                                                  | El prompt de generación restringe la respuesta al contexto disponible, solicita reconocer la falta de evidencia y requiere referencias a las fuentes utilizadas.                                                                                              |
| RNF-07 | Robustez en el procesamiento de PDF | El procesamiento debe preservar el contenido relevante y la estructura documental necesaria para las fases posteriores de recuperación.                              | La solución incorpora extracción, limpieza, estructuración y control de incidencias. La calidad final puede depender de la complejidad visual y estructural de cada documento PDF.                                                                            |
| RNF-08 | Confidencialidad documental         | El sistema debe conservar el nivel de seguridad asociado a los documentos y permitir utilizarlo como criterio de filtrado durante la recuperación.                   | El nivel de seguridad se almacena como metadato documental y puede emplearse para restringir los resultados recuperados. La autenticación de usuarios, la autorización basada en roles y la auditoría de accesos no forman parte del alcance de esta versión. |
| RNF-09 | Usabilidad                          | El sistema debe permitir realizar consultas sin requerir conocimientos técnicos sobre los documentos o el funcionamiento interno del pipeline.                       | La interfaz web facilita la realización de consultas en lenguaje natural, mientras que la CLI se orienta a las tareas de operación y mantenimiento técnico.                                                                                                   |
| RNF-10 | Rendimiento operativo               | El sistema debe separar las tareas costosas de procesamiento e indexación de la consulta final para favorecer un uso interactivo.                                    | El procesamiento documental y la construcción de índices se realizan de forma previa a la consulta. Durante la recuperación se aplican límites sobre candidatos y tamaño de contexto para controlar el coste operativo.                                       |
| RNF-11 | Extensibilidad                      | La arquitectura debe facilitar futuras sustituciones de modelos, recuperadores, fuentes documentales o mecanismos de generación.                                     | La separación entre módulos permite sustituir o ampliar componentes como el modelo de embeddings, el reranker, el generador o los mecanismos de recuperación.                                                                                                 |

### 5.13.4. Restricciones y elementos fuera de alcance

El sistema está condicionado por varias restricciones técnicas y de ejecución. El procesamiento documental, la limpieza y la generación de embeddings dependen de servicios externos configurados mediante credenciales. Asimismo, la generación final requiere disponer de un servidor compatible con Ollama y de un modelo local accesible.

El alcance funcional verificado se limita al procesamiento de documentos en formato PDF. La incorporación de formatos adicionales constituye una posible línea de evolución, pero no forma parte de la versión desarrollada.

La recuperación híbrida requiere una preparación previa del corpus. Para realizar búsquedas deben existir documentos procesados, chunks generados, un índice BM25 persistente y una colección vectorial compatible. Cuando se modifica el contenido documental, la estrategia de chunking, los campos indexables o el modelo de embeddings, los índices deben reconstruirse para mantener la coherencia de los resultados.

El proyecto se ha diseñado como una solución de ejecución local y demostración. La interfaz web puede exponerse temporalmente mediante un túnel externo para facilitar pruebas desde otros dispositivos. Quedan fuera de alcance aspectos como autenticación, autorización por usuario, gestión de sesiones, monitorización, alta disponibilidad, escalabilidad horizontal, auditoría de accesos o integración con infraestructura corporativa.

Finalmente, aunque se incluyen pruebas automatizadas, utilidades de diagnóstico y métricas de recuperación, no se dispone de un conjunto estable y versionado de preguntas con respuestas de referencia que permita presentar resultados cuantitativos globales. Por ello, la calidad del sistema se analiza mediante pruebas funcionales, revisión de los resultados recuperados y métricas aplicadas sobre consultas de evaluación concretas.

### 5.13.5. Síntesis de la propuesta

La solución desarrollada cubre las fases principales de un sistema RAG documental. Permite procesar documentos PDF, extraer y estructurar su contenido, generar fragmentos trazables, construir índices léxicos y vectoriales, combinar ambos mecanismos de recuperación y generar respuestas fundamentadas en el contexto recuperado.

La arquitectura modular permite ejecutar y configurar las distintas fases del pipeline de forma independiente. Asimismo, la trazabilidad entre los fragmentos recuperados y las fuentes mostradas en la respuesta facilita revisar la procedencia de la información utilizada durante la generación.

La propuesta se orienta a un entorno local de consulta documental y constituye una base técnica extensible. Aspectos como la evaluación experimental global, la medición sistemática del rendimiento, la autenticación de usuarios, la autorización corporativa y el despliegue escalable se plantean como líneas de evolución para futuras versiones del sistema.

## 5.14. Diseño del software

El software se ha diseñado como un sistema RAG documental modular, organizado en fases encadenadas que transforman documentos PDF en respuestas fundamentadas en evidencias recuperadas. El diseño diferencia las tareas de preparación del corpus, ejecutadas previamente, de las operaciones de consulta realizadas en tiempo de interacción.

Este apartado describe la estructura interna del sistema, los principales módulos que lo componen, los artefactos que intercambian información entre fases y los flujos dinámicos de indexación y consulta.

### 5.14.1. Criterios de diseño

El diseño se apoya en una arquitectura modular por responsabilidades. Cada fase del pipeline se encarga de una tarea concreta: extracción y limpieza documental, fragmentación, indexación léxica, indexación vectorial, recuperación híbrida, generación de respuestas e interacción con el usuario.

Esta organización permite que los componentes se comuniquen mediante artefactos persistentes y estructuras de datos definidas. De este modo, las fases de procesamiento documental generan salidas reutilizables por el chunking, la indexación y la recuperación, mientras que la generación final trabaja únicamente con los fragmentos recuperados.

Otro criterio central es la separación entre procesamiento *offline* y consulta *online*. Las operaciones asociadas al análisis completo del corpus, como la extracción, limpieza, creación de chunks e indexación, se realizan previamente. Durante la consulta, el sistema reutiliza los índices construidos para recuperar información relevante, preparar el contexto y generar una respuesta.

La trazabilidad también se incorpora como una propiedad transversal. Los documentos, fragmentos y resultados conservan identificadores y metadatos que permiten relacionar cada respuesta con las fuentes documentales utilizadas. Entre estos elementos se incluyen el identificador del documento, el fichero de origen, el identificador del chunk, la sección, las páginas disponibles y el nivel de seguridad asociado.

Finalmente, el diseño favorece la configurabilidad. Los parámetros relacionados con rutas, modelos, recuperación, número de resultados, reranking, contexto de generación e interfaz se gestionan mediante configuración externa y argumentos de línea de comandos.

### 5.14.2. Diseño estático: organización del sistema

La estructura estática se organiza en subsistemas especializados que colaboran mediante contratos de entrada y salida. La siguiente tabla resume los principales módulos del sistema.

| Subsistema | Responsabilidad principal |
| --- | --- |
| Configuración | Centraliza rutas, parámetros de ejecución, modelos, credenciales y valores de configuración del pipeline. |
| Procesamiento documental | Convierte documentos PDF en representaciones Markdown estructuradas y genera metadatos asociados. |
| Registro y metadatos | Mantiene la identidad de cada documento, su hash, estado de procesamiento, páginas, calidad y nivel de seguridad. |
| Chunking | Divide los documentos limpios en fragmentos trazables preparados para indexación y recuperación. |
| Indexación léxica | Construye un índice BM25 sobre representaciones textuales adaptadas a coincidencias terminológicas. |
| Indexación vectorial | Genera embeddings de los chunks y los almacena en una colección vectorial persistente mediante Chroma. |
| Recuperación híbrida | Coordina la recuperación BM25 y vectorial, aplica filtros, fusiona rankings y ejecuta reranking cuando está habilitado. |
| Generación | Construye un contexto evidencial a partir de los resultados recuperados y genera respuestas mediante Ollama. |
| Interfaz de operación | Proporciona comandos para ejecutar las fases del sistema y una interfaz web local para realizar consultas. |
| Diagnóstico y pruebas | Incluye mecanismos de validación, estadísticas, comparación de resultados y pruebas automatizadas. |

La organización de paquetes refleja esta separación de responsabilidades. Los módulos de extracción y limpieza gestionan la transformación inicial de los documentos; el módulo de chunking prepara las unidades recuperables; los componentes de indexación generan estructuras persistentes para búsqueda; el recuperador híbrido coordina los métodos de recuperación; y el módulo de generación transforma los resultados recuperados en una respuesta final.

La interfaz web y la línea de comandos actúan como capas de interacción con el usuario. Ambas reutilizan la misma lógica de recuperación y generación, evitando duplicar el comportamiento principal del sistema.

### 5.14.3. Artefactos e interfaces entre fases

El pipeline utiliza artefactos persistentes para comunicar las diferentes etapas. Esta decisión permite conservar los resultados intermedios, facilitar la trazabilidad y reutilizar las salidas en fases posteriores.

| Artefacto | Finalidad |
| --- | --- |
| `document_raw.md` | Conserva una representación inicial del contenido extraído del PDF, organizada por páginas. |
| `document_limpio.md` | Contiene la versión estructurada y normalizada del documento utilizada por el proceso de chunking. |
| `document_metadata.json` | Almacena identificadores, hash, fichero de origen, páginas, estado de procesamiento, información de calidad y nivel de seguridad. |
| `chunks.json` | Contiene los fragmentos generados a partir del documento limpio, junto con sus metadatos y campos preparados para indexación. |
| Índice BM25 | Persiste la estructura de recuperación léxica, los chunks indexados y la configuración empleada. |
| Colección Chroma | Almacena los embeddings y metadatos necesarios para la recuperación semántica. |

El contrato más relevante del sistema es `chunks.json`, ya que conecta la preparación documental con los mecanismos de recuperación. Cada fragmento conserva información como `chunk_id`, `document_id`, fichero de origen, secciones, páginas, contenido, nivel de seguridad y estadísticas de tamaño.

Además, el diseño define tres representaciones textuales para cada chunk:

- `content`: contenido principal del fragmento, utilizado para mostrar evidencias y construir el contexto de generación.
- `content_for_bm25`: representación enriquecida para recuperación léxica.
- `content_for_embedding`: representación contextualizada para la generación de embeddings.

Esta separación permite adaptar el mismo fragmento a las necesidades de cada recuperador sin modificar la unidad documental original.

Los resultados de BM25 y de la recuperación vectorial se transforman a una estructura común que incluye identificador del chunk, contenido, puntuación, rango, recuperador de origen y metadatos. A partir de esa estructura compartida, el sistema puede combinar resultados, aplicar reranking y generar fuentes numeradas para la respuesta final.

### 5.14.4. Diseño dinámico: flujo de preparación e indexación

El flujo de preparación comienza con la incorporación de uno o varios documentos PDF. El sistema calcula una huella criptográfica del fichero y utiliza un registro documental para identificar los documentos ya procesados.

A continuación, el contenido se extrae página a página y se conserva en una representación inicial. Posteriormente, el texto se limpia y estructura en formato Markdown, preservando títulos, secciones, listas, tablas y otros elementos relevantes para la recuperación posterior.

Una vez generado el documento limpio, el proceso de chunking analiza su estructura Markdown y crea fragmentos coherentes. Durante esta etapa se conservan las secciones, las páginas disponibles, los identificadores documentales y los campos textuales destinados a BM25 y embeddings.

Los chunks resultantes alimentan dos procesos de indexación complementarios:

1. **Indexación léxica:** tokeniza el contenido preparado para BM25 y construye un índice persistente orientado a coincidencias terminológicas.
2. **Indexación vectorial:** genera embeddings de los fragmentos y los almacena en una colección Chroma junto con sus metadatos.

La separación de ambos índices permite combinar búsquedas basadas en términos concretos con búsquedas basadas en similitud semántica.

```text
PDF
  ↓
Extracción documental
  ↓
document_raw.md
  ↓
Limpieza y estructuración
  ↓
document_limpio.md + document_metadata.json
  ↓
Chunking
  ↓
chunks.json
  ├── Índice BM25
  └── Colección vectorial Chroma
```

### 5.14.5. Diseño dinámico: flujo de consulta y generación

El flujo de consulta se inicia cuando el usuario formula una pregunta desde la línea de comandos o desde la interfaz web. Ambas vías de interacción reutilizan la misma lógica de recuperación y generación, por lo que el comportamiento principal del sistema se mantiene independiente de la capa desde la que se realiza la consulta.

En primer lugar, la consulta se prepara junto con los parámetros de ejecución seleccionados, como el número de resultados de cada recuperador, los filtros por metadatos, el número de candidatos destinados al reranking o el tamaño máximo del contexto. Cuando se indican filtros, estos se aplican sobre los metadatos asociados a los chunks para restringir la búsqueda según atributos como el documento de origen, el fichero, la versión de procesamiento o el nivel de seguridad.

A continuación, la pregunta se envía de forma paralela a los dos mecanismos de recuperación disponibles:

1. **Recuperación léxica:** el índice BM25 identifica fragmentos relevantes a partir de coincidencias terminológicas entre la consulta y la representación `content_for_bm25` de los chunks.
2. **Recuperación semántica:** la consulta se transforma en un embedding compatible con la colección vectorial y se recuperan los fragmentos más próximos mediante similitud semántica.

Los resultados de ambos recuperadores se normalizan a una estructura común que conserva el identificador del chunk, el contenido, la puntuación, la posición en el ranking, el recuperador de origen y los metadatos documentales. Posteriormente, los rankings se fusionan mediante *Reciprocal Rank Fusion* (RRF), una estrategia que combina las posiciones obtenidas por cada fragmento en los recuperadores léxico y vectorial.

Cuando el reranking está habilitado, los candidatos resultantes de la fusión se reordenan mediante un modelo específico que evalúa la relevancia conjunta de cada par formado por la consulta y el fragmento recuperado. Este paso permite priorizar las evidencias más adecuadas antes de construir el contexto que recibirá el modelo generativo.

Finalmente, el sistema selecciona los fragmentos mejor posicionados y construye un contexto evidencial estructurado. Cada evidencia conserva referencias al documento, sección, páginas disponibles e identificador del chunk, lo que permite asociar la respuesta final con sus fuentes documentales. Este contexto, junto con la pregunta original e instrucciones de generación, se envía al modelo accesible mediante Ollama.

El modelo genera una respuesta en lenguaje natural apoyada en las evidencias recuperadas. Las instrucciones de generación orientan la respuesta para utilizar el contexto proporcionado, reconocer situaciones de evidencia insuficiente y citar las fuentes correspondientes mediante referencias numeradas.

```text
Consulta del usuario
  ↓
Preparación de parámetros y filtros
  ↓
Recuperación léxica BM25 + recuperación semántica vectorial
  ↓
Normalización de resultados
  ↓
Fusión de rankings mediante RRF
  ↓
Reranking opcional de candidatos
  ↓
Selección de evidencias y construcción del contexto
  ↓
Generación de respuesta mediante Ollama
  ↓
Respuesta final con referencias a las fuentes
```

## 5.15. Gestión de datos e información

La gestión de datos e información se estructura como un ciclo documental persistente que transforma cada documento PDF en representaciones textuales, estructuradas e indexadas para su consulta posterior. El proceso conserva la relación entre el documento original, los artefactos derivados, los fragmentos recuperables y las evidencias utilizadas durante la generación de respuestas.

Esta organización permite mantener la procedencia de la información a lo largo de todo el pipeline. De este modo, una respuesta puede vincularse con los fragmentos recuperados y, a través de sus metadatos, con el documento, sección y páginas de las que procede la evidencia.

### 5.15.1. Tipos de datos e información gestionados

El sistema parte de documentos PDF corporativos almacenados en el directorio `PDFs/` o indicados mediante línea de comandos. Estos archivos constituyen la fuente primaria de información y se procesan antes de incorporarse a los mecanismos de recuperación.

Durante el procesamiento se generan los siguientes artefactos:

* `document_raw.md`: conserva una representación inicial del contenido extraído del documento.
* `document_limpio.md`: contiene la versión normalizada y estructurada en Markdown utilizada en las fases posteriores.
* `document_metadata.json`: almacena la información descriptiva, técnica y de control asociada al documento.
* `chunks.json`: contiene los fragmentos recuperables generados a partir del documento limpio y sus metadatos.

Markdown se utiliza como formato intermedio para representar la estructura semántica extraída del PDF, incluyendo encabezados, listas, bloques textuales y tablas cuando su extracción resulta fiable. Por su parte, JSON permite almacenar metadatos y estructuras de datos reutilizables entre los distintos módulos del sistema.

La unidad principal de recuperación es el fragmento o *chunk*. Cada chunk incluye contenido textual, identificadores, referencias al documento de origen, ruta de sección, páginas cuando están disponibles y nivel de seguridad. Además, incorpora tres representaciones textuales adaptadas a finalidades diferentes:

* `content`: contenido principal del fragmento utilizado como evidencia y para construir el contexto de generación.
* `content_for_bm25`: representación enriquecida empleada por el índice léxico BM25.
* `content_for_embedding`: representación contextualizada utilizada para generar los embeddings.

El sistema también gestiona parámetros de ejecución, rutas, modelos, configuraciones de recuperación y estadísticas de indexación. Las credenciales y los valores dependientes del entorno se mantienen en el archivo `.env`, separado del código fuente y excluido del control de versiones.

### 5.15.2. Ciclo de vida documental

El ciclo de vida comienza con la incorporación de un documento PDF. Durante esta etapa, el sistema valida el archivo, calcula su hash SHA-256 y registra su identidad documental. Este identificador permite reconocer documentos ya procesados y asociar sus artefactos derivados con el fichero de origen.

El contenido extraído se almacena inicialmente en `document_raw.md`. A continuación, la fase de limpieza y estructuración genera `document_limpio.md`, una representación normalizada que facilita la segmentación posterior y reduce el ruido documental no relevante para la recuperación.

Posteriormente, el módulo de *chunking* transforma el documento limpio en fragmentos recuperables. Cada fragmento recibe un identificador propio y conserva su relación con el documento padre mediante campos como `document_id`, `source_file`, `file_hash_sha256` y `section_path`. Asimismo, incorpora información de tamaño, páginas disponibles, nivel de seguridad y los campos textuales necesarios para las fases de indexación.

A partir de `chunks.json`, el sistema genera dos estructuras de recuperación persistentes:

* Un índice BM25 para consultas basadas en coincidencias terminológicas.
* Una colección vectorial Chroma para consultas basadas en similitud semántica entre embeddings.

La separación entre los artefactos documentales y los índices permite regenerar las estructuras de búsqueda sin modificar el contenido procesado de los documentos.

### 5.15.3. Metadatos, trazabilidad y procedencia

La trazabilidad se fundamenta en el uso de identificadores y metadatos conservados desde el procesamiento inicial hasta la respuesta final. Cada documento dispone de un identificador propio, un hash SHA-256 y una carpeta de salida asociada que agrupa los resultados generados durante las distintas fases.

El archivo `document_metadata.json` reúne información como:

* `document_id`
* `source_file`
* `normalized_name`
* `original_path`
* `output_dir`
* `file_hash_sha256`
* `file_size_bytes`
* `page_count`
* nivel de seguridad
* estados e información de las fases de extracción, limpieza y chunking

Además, el registro global `outputs/document_registry.json` mantiene una referencia centralizada de los documentos procesados, sus hashes, identificadores y directorios de salida. Esta estructura facilita la identificación de ficheros ya incorporados al corpus y evita reprocesamientos innecesarios.

Cada chunk conserva metadatos de procedencia, entre ellos `chunk_id`, `document_id`, `source_file`, `file_hash_sha256`, `pages`, `section_path`, `security_level`, `token_count` y `char_count`. Gracias a estos campos, un resultado recuperado puede relacionarse con el fragmento concreto, el documento de origen y la sección documental correspondiente.

Durante la generación, los fragmentos seleccionados se presentan como fuentes identificadas mediante etiquetas como `[S1]`, `[S2]` o `[S3]`. Estas referencias permiten asociar la respuesta generada con las evidencias recuperadas y facilitan la revisión de la información utilizada.

### 5.15.4. Persistencia y organización de artefactos

La persistencia del sistema se distribuye principalmente entre los directorios `outputs/` y `data/indexes/`.

El directorio `outputs/` conserva los artefactos derivados de cada documento procesado:

```text
outputs/
├── document_registry.json
└── <documento>/
    ├── document_raw.md
    ├── document_limpio.md
    ├── document_metadata.json
    └── chunks.json
```

Por su parte, `data/indexes/` almacena las estructuras generadas durante la indexación:

```text
data/indexes/
├── bm25/
└── chroma/
```

El índice BM25 y la colección Chroma contienen información derivada de los chunks, junto con los identificadores y metadatos necesarios para recuperar la procedencia de cada resultado. Los índices no sustituyen los artefactos documentales originales, sino que actúan como estructuras especializadas para realizar búsquedas eficientes sobre el corpus procesado.

### 5.15.5. Coherencia y actualización de la información

La coherencia entre los documentos procesados, los chunks y los índices debe mantenerse durante la evolución del corpus. Cuando se modifica el contenido de un documento, la estrategia de chunking, los campos empleados para indexación o el modelo de embeddings, es necesario reconstruir los índices afectados.

El uso de hashes, identificadores persistentes y artefactos intermedios permite identificar el origen de los cambios y repetir únicamente las fases necesarias. No obstante, la actualización de los índices se realiza mediante procedimientos operativos explícitos, por lo que la responsabilidad de regenerarlos cuando se modifica el corpus o la configuración recae en el proceso de mantenimiento del sistema.

Esta organización proporciona una base reproducible para el tratamiento de la información documental, facilita la revisión de la procedencia de las respuestas y permite evolucionar los componentes de recuperación sin perder el vínculo con los documentos fuente.

## 5.16. Pruebas llevadas a cabo

La validación del sistema se realizó en distintos niveles con el objetivo de comprobar tanto la corrección técnica de los componentes como la calidad de la recuperación de información. Esta separación resulta especialmente relevante en un sistema *Retrieval-Augmented Generation* (RAG): que el software se ejecute sin errores no implica necesariamente que recupere la evidencia adecuada, y una respuesta redactada de forma fluida no garantiza que esté respaldada por los documentos disponibles.

Por este motivo, las pruebas se organizaron en tres grupos complementarios:

1. pruebas automáticas de los módulos y de sus contratos de datos;
2. pruebas cualitativas mediante lotes de preguntas y revisión de los chunks recuperados;
3. evaluación cuantitativa del *retrieval* mediante datasets anotados.

### 5.16.1. Pruebas automáticas por componentes

El repositorio utiliza el framework `unittest` de Python. Las pruebas se ejecutan mediante los siguientes comandos:

```bash
python -m compileall src tests
python -m unittest discover -s tests
```

La compilación comprueba que los módulos de código y las pruebas no contienen errores sintácticos. La suite de `unittest` valida de forma aislada los principales componentes del sistema, utilizando directorios temporales y clientes simulados cuando una prueba dependería de OpenAI, Ollama, Chroma o del modelo de reranking. De este modo, las pruebas son repetibles y no requieren efectuar llamadas externas para verificar la lógica propia del proyecto.

| Nivel de prueba            | Elementos comprobados                                                                                                                                                                          |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Extracción y procesamiento | Generación de `document_raw.md`, `document_limpio.md` y `document_metadata.json`; cálculo del hash; deduplicación; tratamiento de páginas fallidas; limpieza por lotes en documentos extensos. |
| Limpieza                   | Preservación de información crítica, normalización de encabezados, eliminación de ruido visual y tratamiento de tablas.                                                                        |
| Metadatos y seguridad      | Persistencia del identificador documental, hash, registro de documentos y normalización de los niveles de seguridad A-D.                                                                       |
| Chunking                   | Generación de `chunks.json`, conservación de trazabilidad, tratamiento de cláusulas, preguntas frecuentes, listas y tablas, y control del tamaño de los chunks.                                |
| BM25                       | Tokenización, construcción y persistencia del índice, carga posterior y búsqueda léxica.                                                                                                       |
| Embeddings y Chroma        | Preparación del texto vectorizable, metadatos compatibles con Chroma, inserción de vectores y formato de los resultados.                                                                       |
| Retrieval híbrido          | Fusión RRF, filtros documentales y de seguridad, reranking y conservación de puntuaciones y posiciones.                                                                                        |
| Generación                 | Construcción del contexto numerado, instrucciones de *grounding*, respuesta ante evidencia insuficiente, *streaming* en CLI y formato de fuentes.                                              |
| Interfaz web y ngrok       | Construcción del contenido de respuesta, exposición de fuentes, carga de recursos estáticos y creación del túnel remoto.                                                                       |

Estas pruebas verifican los contratos entre fases. Por ejemplo, comprueban que el módulo de *chunking* produzca los campos requeridos por BM25 y Chroma, y que la fase de recuperación preserve los metadatos que utiliza posteriormente el generador para construir las fuentes. No obstante, se trata principalmente de pruebas funcionales con casos controlados; por sí solas no miden la relevancia de los resultados sobre el corpus completo.

### 5.16.2. Pruebas cualitativas de recuperación

La primera aproximación a la evaluación de calidad consistió en ejecutar conjuntos de preguntas representativas y revisar manualmente los chunks devueltos por el sistema. Para ello se empleó el comando `batch`, que recibe un fichero de preguntas y genera, para cada una, una lista ordenada de fragmentos recuperados:

```bash
python -m src.retrieval.hybrid.cli batch \
  --questions-file preguntas.txt \
  --output retrieval_batch.json \
  --bm25-index data/indexes/bm25 \
  --chroma-persist-dir data/indexes/chroma \
  --chroma-collection rag_chunks_openai
```

El fichero resultante permite inspeccionar el documento de origen, el identificador del chunk, la sección, las páginas disponibles, el contenido, la posición en el ranking y las puntuaciones asociadas a la fusión y al reranking.

La revisión cualitativa se centró en los siguientes criterios:

* que el fragmento respondiese total o parcialmente a la pregunta;
* que procediese del documento y de la sección adecuados;
* que conservara el contexto necesario para interpretar la información;
* que no se tratase únicamente de una coincidencia léxica superficial;
* que las preguntas con códigos o términos exactos fueran recuperables por BM25;
* que las paráfrasis y preguntas conceptuales fueran recuperables mediante embeddings;
* que el reranker promoviese los candidatos realmente relacionados con la consulta;
* que se mantuvieran la trazabilidad y los filtros de seguridad.

Este procedimiento permite detectar situaciones que una métrica agregada puede ocultar, como chunks redundantes, fragmentos correctos pero incompletos, evidencias repartidas entre varias secciones o candidatos aparentemente relevantes que no responden realmente a la consulta. Las pruebas incluyeron preguntas sobre documentos y contenidos de distinta naturaleza, así como consultas con diferentes grados de especificidad y dificultad.

### 5.16.3. Construcción de los datasets de evaluación

Para automatizar una parte de la evaluación se crearon datasets bajo `data/evaluation/`. Cada entrada contiene una pregunta y una referencia esperada, normalmente uno o varios `expected_chunk_ids`; algunos datasets también pueden utilizar `expected_source_file`. Se añadieron campos descriptivos, como categoría, dificultad y anotación, para facilitar el análisis posterior.

En el estado evaluado se dispuso de tres conjuntos de preguntas:

| Dataset                                             | Número de preguntas | Ámbito                                                                       |
| --------------------------------------------------- | ------------------: | ---------------------------------------------------------------------------- |
| `retrieval_questions_contrato_servicios_2024.json`  |                  43 | Contrato de servicios, mantenimiento, infraestructura y cláusulas asociadas. |
| `retrieval_questions_confeccion_formularios.json`   |                  46 | Manual técnico de confección de formularios.                                 |
| `retrieval_questions_AHORA_Analytics_baseline.json` |                  14 | Documento comercial y funcional de AHORA Analytics.                          |

No resulta viable construir y mantener manualmente un dataset exhaustivo para cada documento del corpus. La anotación de todos los documentos exigiría revisar una gran cantidad de preguntas y chunks esperados cada vez que cambiase el proceso de limpieza o *chunking*. Por ello, se adoptó una estrategia de muestreo: seleccionar documentos de naturaleza diferente, preparar preguntas representativas, combinar evaluación automática con inspección manual y extraer conclusiones prudentes sobre el comportamiento observado.

En este apartado se presentan resultados cuantitativos agregados correspondientes al dataset del contrato de servicios. Los otros conjuntos se utilizaron como material complementario para revisión cualitativa, diagnóstico y comprobación del comportamiento del sistema sobre documentos de distinta naturaleza, sin presentar en esta versión métricas agregadas equivalentes.

La metodología no pretende demostrar una tasa de acierto universal para cualquier documento del corpus. Su objetivo es comprobar el funcionamiento del enfoque sobre casos representativos, identificar patrones de fallo y disponer de una base reproducible para comparar configuraciones futuras.

### 5.16.4. Evaluación cuantitativa del retrieval

La evaluación automática se ejecuta con el comando `eval`. El siguiente ejemplo corresponde al dataset del contrato de servicios de 2024:

```bash
python -m src.retrieval.hybrid.cli eval \
  --dataset data/evaluation/retrieval_questions_contrato_servicios_2024.json \
  --bm25-index data/indexes/bm25 \
  --chroma-persist-dir data/indexes/chroma \
  --chroma-collection rag_chunks_openai \
  --rerank-candidate-k 30 \
  --rerank-top-k 6
```

Para cada pregunta, el sistema ejecuta cuatro variantes de recuperación:

1. BM25;
2. embeddings;
3. fusión híbrida mediante *Reciprocal Rank Fusion* (RRF);
4. fusión RRF seguida de reranking local con `BAAI/bge-reranker-v2-m3`.

La evaluación considera un acierto cuando alguno de los chunks esperados —o, cuando procede, la fuente esperada— aparece en la lista recuperada. Las métricas empleadas son:

* **Hit@k**: proporción de preguntas para las que aparece una referencia esperada entre los primeros `k` resultados.
* **MRR (*Mean Reciprocal Rank*)**: media del inverso de la posición del primer resultado esperado, por lo que premia que la evidencia correcta aparezca en posiciones altas.
* **Failures**: preguntas para las que la referencia anotada no aparece dentro del corte evaluado.

Dado que la variante con reranking devuelve un máximo de seis resultados, la comparación cuantitativa se limita a Hit@1, Hit@3 y Hit@5. De este modo, todas las métricas se calculan dentro del límite de resultados disponible para las cuatro configuraciones evaluadas.

Los resultados deben interpretarse junto con la versión concreta del corpus, los chunks, los índices persistidos, la colección vectorial, el modelo de embeddings y los parámetros de recuperación empleados. Para reproducir la evaluación es necesario conservar estos artefactos y ejecutar el mismo dataset con la misma configuración.

### 5.16.5. Resultados obtenidos

La evaluación realizada sobre las 43 preguntas del dataset `retrieval_questions_contrato_servicios_2024.json` produjo los siguientes resultados:

| Método                      |   Hit@1 |       Hit@3 |       Hit@5 |       MRR |
| --------------------------- | ------: | ----------: | ----------: | --------: |
| BM25                        |  2,33 % |     65,12 % |     76,74 % |     0,337 |
| Embeddings                  |  4,65 % |     62,79 % |     74,42 % |     0,341 |
| Híbrido RRF                 |  2,33 % |     69,77 % |     76,74 % |     0,331 |
| Híbrido RRF + reranking BGE | 30,23 % | **79,07 %** | **95,35 %** | **0,568** |

Dado que el sistema construye el contexto generativo a partir de un conjunto reducido de evidencias, se considera especialmente relevante analizar Hit@3 junto con Hit@5 y MRR. Hit@3 permite comprobar si la evidencia anotada se sitúa entre los primeros resultados, donde tiene una mayor probabilidad de formar parte del contexto final utilizado por el modelo generativo.

En la configuración híbrida con reranking, Hit@3 alcanzó el 79,07 %. Esto significa que, en 34 de las 43 preguntas evaluadas, al menos uno de los chunks anotados como relevantes apareció entre los tres primeros resultados. Al ampliar el corte a cinco resultados, la cobertura alcanzó el 95,35 %, equivalente a 41 preguntas.

El Hit@1 de las configuraciones sin reranking es reducido. Sin embargo, esta métrica debe interpretarse con cautela, ya que el corpus contiene documentos extensos y fragmentos con contenidos próximos entre sí. Una misma cláusula, requisito o explicación puede aparecer desarrollada en varios chunks consecutivos o en secciones relacionadas. En consecuencia, el primer resultado puede ser distinto del `expected_chunk_id` anotado y, aun así, contener información suficiente para responder correctamente a la pregunta. En esos casos, la métrica basada en identificadores concretos contabiliza el resultado como fallo aunque el fragmento recuperado pueda ser funcionalmente válido.

Esta situación también puede producirse cuando una respuesta requiere combinar varias evidencias. El primer chunk puede aportar una parte útil de la información y el chunk anotado como referencia aparecer en segunda o tercera posición. Por este motivo, Hit@3 y Hit@5 complementan la lectura de Hit@1, sin sustituir la importancia de que los resultados más relevantes aparezcan en posiciones altas.

Los resultados muestran que el reranker produjo la mejora más significativa de la configuración evaluada. Hit@3 pasó del 69,77 % con RRF al 79,07 % después del reranking, mientras que el MRR aumentó de 0,331 a 0,568. Asimismo, Hit@5 alcanzó el 95,35 %. La principal aportación del reranker fue reordenar de manera más útil los candidatos recuperados previamente por BM25 y embeddings, situando la evidencia anotada en posiciones más cercanas al inicio.

Esta mejora debe interpretarse correctamente: el reranker actúa sobre los candidatos ya recuperados, por lo que no incorpora evidencia que no haya sido devuelta previamente por BM25 o por la recuperación vectorial. Su contribución consiste en mejorar la ordenación de esos candidatos y priorizar los fragmentos más adecuados antes de la construcción del contexto.

Los diagnósticos por pregunta refuerzan esta interpretación. En varios casos, el chunk esperado estaba presente en posiciones bajas del conjunto fusionado mediante RRF y el reranker lo promovió a las primeras posiciones. También se observaron consultas en las que el reranker empeoró ligeramente la posición de la evidencia relevante y un caso en el que el candidato correcto llegó a la fase RRF, pero quedó fuera del conjunto final rerankeado. Por tanto, la mejora es clara en términos agregados, aunque no se produce de forma uniforme en todas las preguntas.

### 5.16.6. Interpretación y alcance de los resultados

Las métricas anteriores evalúan la **recuperación de evidencia**, no la corrección semántica completa de la respuesta generada por Ollama. Un Hit@3 positivo indica que el contexto esperado está disponible entre los primeros resultados, pero la calidad de la respuesta final depende también de la suficiencia de los fragments recuperados, de la posible necesidad de combinar varias fuentes y de que el modelo generativo respete las instrucciones de *grounding*.

Del mismo modo, el criterio basado en `expected_chunk_ids` presenta limitaciones. Un fragmento distinto del anotado puede contener una respuesta válida y ser contabilizado como fallo; también puede ocurrir que una pregunta necesite varios fragmentos, mientras que Hit@k solo comprueba la posición del primer resultado esperado. Cuando cambia el proceso de *chunking*, los identificadores pueden variar y es necesario revisar las anotaciones y reconstruir los índices correspondientes.

Por estas razones, el resultado de Hit@3 cercano al 80 % debe presentarse como un resultado asociado al dataset y a la configuración evaluados, no como una precisión global garantizada para todo el corpus. Las conclusiones se apoyan conjuntamente en:

* las pruebas unitarias y de integración de los contratos del software;
* la inspección cualitativa de lotes de preguntas;
* los datasets representativos disponibles;
* las métricas Hit@k y MRR;
* el análisis de los fallos y de los cambios de posición causados por el reranker.

En conjunto, las pruebas realizadas permiten afirmar que la arquitectura híbrida con reranking mejora de forma relevante la ordenación de evidencias dentro del escenario evaluado. No obstante, la ampliación de los datasets, la anotación de múltiples evidencias válidas por pregunta y la evaluación sobre más documentos del corpus constituyen líneas de mejora necesarias para obtener una caracterización cuantitativa más amplia del sistema.

## 5.17. Manual de usuario

### 5.17.1. Finalidad y público objetivo

Este manual describe la instalación, configuración y utilización del sistema RAG desarrollado. La aplicación permite procesar documentos PDF, construir los índices necesarios para su consulta y generar respuestas fundamentadas en los fragmentos recuperados.

Está dirigido principalmente al personal técnico encargado de instalar, configurar, mantener y actualizar el sistema. Los usuarios finales pueden utilizar la interfaz web para realizar consultas sobre el corpus documental sin necesidad de conocer el funcionamiento interno del pipeline.

El flujo de uso habitual comprende la preparación del entorno, la configuración del archivo `.env`, la incorporación y procesamiento de documentos PDF, la construcción de índices y la consulta mediante interfaz web o línea de comandos.

### 5.17.2. Requisitos de ejecución

| Requisito                            | Finalidad                                                                               |
| ------------------------------------ | --------------------------------------------------------------------------------------- |
| Windows con PowerShell               | Ejecución de los comandos del proyecto.                                                 |
| Python 3.11                          | Ejecución de los módulos de procesamiento, indexación y consulta.                       |
| Copia local del proyecto             | Acceso al código, la configuración y los directorios de datos.                          |
| Conexión a Internet                  | Uso de los servicios de OpenAI durante extracción, limpieza y generación de embeddings. |
| Clave de OpenAI                      | Autenticación de las operaciones que utilizan modelos externos.                         |
| Ollama instalado y modelo descargado | Generación local de respuestas.                                                         |
| Navegador web                        | Acceso a la interfaz de consulta.                                                       |
| Espacio de almacenamiento disponible | Conservación de documentos procesados, índices y modelos locales.                       |
| GPU compatible con CUDA, recomendada | Aceleración del reranking y de la generación local mediante Ollama.                     |
| ngrok instalado y autenticado        | Exposición temporal de la interfaz desde otros dispositivos, cuando sea necesario.      |

El sistema puede ejecutarse tanto en CPU como en una GPU compatible con CUDA. La ejecución en CPU permite utilizar todas las fases del proyecto, aunque la generación local de respuestas y el reranking pueden presentar tiempos de espera elevados. Para un uso interactivo con tiempos de respuesta adecuados, se recomienda disponer de una GPU compatible con CUDA, especialmente al utilizar modelos locales de mayor tamaño.

### 5.17.3. Instalación y configuración inicial

Los comandos deben ejecutarse desde la raíz del proyecto, donde se encuentran los directorios `src/`, `PDFs/`, `outputs/`, `data/` y el archivo `requirements.txt`.

En primer lugar, se crea y activa un entorno virtual con Python 3.11:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

A continuación, se instalan las dependencias del proyecto:

```powershell
python -m pip install -r requirements.txt
```

La configuración operativa se centraliza en el archivo `.env`, situado en la raíz del proyecto. Este archivo contiene credenciales, rutas, modelos y parámetros dependientes del entorno, por lo que debe mantenerse separado del código fuente y excluirse del control de versiones.

Las variables principales para la ejecución son las siguientes:

| Variable                 | Finalidad                                                |
| ------------------------ | -------------------------------------------------------- |
| `OPENAI_API_KEY`         | Clave utilizada por los servicios de OpenAI.             |
| `PDF_INPUT_DIR`          | Directorio que contiene los documentos PDF de entrada.   |
| `OUTPUT_DIR`             | Directorio donde se almacenan los documentos procesados. |
| `OLLAMA_MODEL`           | Modelo local empleado para generar respuestas.           |
| `OLLAMA_BASE_URL`        | Dirección del servicio local de Ollama.                  |
| `CHROMA_PERSIST_DIR`     | Directorio de persistencia de la base vectorial.         |
| `CHROMA_COLLECTION_NAME` | Nombre de la colección vectorial de Chroma.              |

También pueden configurarse parámetros avanzados, como `DEFAULT_SECURITY_LEVEL`, `DOCUMENT_REGISTRY_PATH`, `OPENAI_EMBEDDING_MODEL`, `OPENAI_EMBEDDING_DIMENSIONS`, `HYBRID_*`, `RERANK_*` y `NGROK_AUTHTOKEN`.

Una configuración habitual puede utilizar las siguientes rutas:

```text
PDF_INPUT_DIR=PDFs
OUTPUT_DIR=outputs
CHROMA_PERSIST_DIR=data/indexes/chroma
CHROMA_COLLECTION_NAME=rag_chunks_openai
```

Antes de continuar, se recomienda comprobar la versión de Python y la disponibilidad de los modelos locales:

```powershell
python --version
ollama list
```

El modelo definido mediante `OLLAMA_MODEL` debe aparecer en la salida de `ollama list`. En caso contrario, debe descargarse mediante:

```powershell
ollama pull <modelo_configurado>
```

Asimismo, el servicio de Ollama debe estar iniciado y accesible en la dirección indicada por `OLLAMA_BASE_URL`.

### 5.17.4. Preparación e indexación del corpus documental

Los documentos PDF que formarán parte del corpus deben copiarse en el directorio configurado mediante `PDF_INPUT_DIR`, que por defecto corresponde a `PDFs/`.

```text
PDFs/
├── documento_1.pdf
├── documento_2.pdf
└── ...
```

El flujo recomendado para procesar el corpus completo es:

```powershell
python -m src.cli pipeline --build-embeddings
```

Este comando ejecuta de forma secuencial el procesamiento de los documentos, la extracción y limpieza del contenido, la generación de metadatos, el *chunking*, la construcción del índice BM25 y la creación de embeddings en Chroma.

Como resultado, se generan artefactos documentales en `outputs/` e índices persistentes en `data/indexes/`:

```text
outputs/<documento>/
├── document_raw.md
├── document_limpio.md
├── document_metadata.json
└── chunks.json

data/indexes/
├── bm25/
└── chroma/
```

Para tareas de mantenimiento o reconstrucción parcial, las fases pueden ejecutarse de forma independiente:

```powershell
python -m src.cli process-all

python -m src.cli chunk-all

python -m src.indexing.bm25.cli index-dir --input outputs --output data/indexes/bm25

python -m src.indexing.embeddings.cli index-dir --input outputs --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

El estado de la colección vectorial puede consultarse mediante:

```powershell
python -m src.indexing.embeddings.cli stats --persist-dir data/indexes/chroma --collection rag_chunks_openai
```

Cuando se añaden o modifican documentos, cambian los chunks, los campos indexables o el modelo de embeddings, deben regenerarse las fases e índices afectados para mantener la coherencia del corpus.

### 5.17.5. Consulta mediante interfaz web y línea de comandos

La interfaz web constituye el método principal de consulta para usuarios finales. Antes de iniciarla, deben existir un índice BM25 y una colección Chroma generados durante la preparación del corpus.

```powershell
python -m src.retrieval.hybrid.cli chat-ui --host 127.0.0.1 --port 7860 --open-browser --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

El parámetro `--open-browser` abre automáticamente la interfaz en el navegador predeterminado. La dirección local de acceso es:

```text
http://127.0.0.1:7860
```

El usuario debe formular una pregunta relacionada con el corpus y revisar la respuesta generada junto con las fuentes documentales mostradas. Las referencias `[S1]`, `[S2]` o `[S3]` permiten identificar los fragmentos recuperados que respaldan la respuesta.

Para detener la interfaz, debe pulsarse `Ctrl + C` en la ventana de PowerShell donde se ejecuta el servidor.

La línea de comandos permite recuperar evidencias o generar respuestas sin utilizar la interfaz web. Para realizar una búsqueda documental:

```powershell
python -m src.retrieval.hybrid.cli search --query "¿Qué condiciones establece el documento consultado?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --final-top-k 5 --output-format pretty
```

Para generar una respuesta fundamentada en los resultados recuperados:

```powershell
python -m src.retrieval.hybrid.cli answer --query "¿Qué condiciones establece el documento consultado?" --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai --output-format markdown
```

La salida incluye la respuesta generada y las fuentes utilizadas como evidencia. Esta consulta constituye también una comprobación práctica de que los índices y el servicio de Ollama se encuentran disponibles.

### 5.17.6. Acceso remoto temporal mediante ngrok

La interfaz web puede exponerse temporalmente mediante ngrok para facilitar pruebas desde otros dispositivos conectados a Internet.

```powershell
python -m src.retrieval.hybrid.cli chat-ui --ngrok --host 127.0.0.1 --port 7860 --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

El comando inicia la interfaz local y muestra una URL HTTPS pública. Al detener el proceso mediante `Ctrl + C`, también se finaliza el túnel temporal asociado.

Esta funcionalidad está destinada exclusivamente a pruebas controladas. La versión actual no incorpora autenticación de usuarios ni control de acceso, por lo que la URL pública no debe compartirse de forma indiscriminada ni utilizarse para exponer documentación corporativa sensible.

### 5.17.7. Limitaciones operativas

La interfaz actual no se ha diseñado como una solución multiusuario ni incorpora procesamiento concurrente de consultas. Las peticiones se atienden de forma secuencial: mientras una consulta se encuentra en las fases de recuperación y generación, las solicitudes posteriores permanecen pendientes y no inician su procesamiento hasta que finaliza la anterior.

Asimismo, el rendimiento de la consulta depende del modelo local seleccionado, de los recursos disponibles y del uso de CPU o GPU. Para escenarios de uso interactivo, la disponibilidad de una GPU compatible con CUDA resulta especialmente recomendable.

## 5.18. Principales aportaciones

Las principales aportaciones de este trabajo se derivan del diseño e implementación de un sistema RAG orientado a la consulta de documentación corporativa en formato PDF. La contribución no consiste en presentar como novedosas técnicas individuales, como BM25, embeddings, *Reciprocal Rank Fusion* (RRF) o reranking, sino en integrarlas de forma coherente dentro de una solución documental completa, trazable y operativa.

El resultado es un sistema capaz de transformar documentos PDF en conocimiento consultable, recuperar evidencias relevantes y generar respuestas vinculadas con sus fuentes documentales.

### 5.18.1. Pipeline documental reproducible para la preparación del conocimiento

La primera aportación consiste en un pipeline que transforma documentos PDF en información estructurada y preparada para su recuperación. El flujo abarca la extracción del contenido, su limpieza y estructuración en Markdown, la generación de metadatos, la fragmentación documental y la creación de índices de búsqueda.

La separación entre las tareas de preparación del corpus y las consultas permite procesar e indexar los documentos previamente, reutilizando después los resultados durante la interacción con el usuario. Esta organización facilita actualizar fases concretas del pipeline sin necesidad de repetir todo el procesamiento documental.

### 5.18.2. Modelo de datos orientado a trazabilidad y procedencia

El proyecto incorpora un modelo de datos que mantiene la relación entre el documento original, sus representaciones procesadas, los fragmentos recuperables y las respuestas generadas.

Cada documento y cada fragmento conserva identificadores, hash de contenido, referencia al archivo de origen, secciones, páginas disponibles y nivel de seguridad documental. Estos metadatos permiten rastrear una evidencia recuperada hasta su documento y sección de procedencia.

Asimismo, los chunks incluyen representaciones textuales diferenciadas para la búsqueda léxica, la indexación semántica y la construcción del contexto de generación. Esta separación permite adaptar la información a cada mecanismo de recuperación sin perder el vínculo con la fuente original.

### 5.18.3. Recuperación híbrida con reordenación de evidencias

Una aportación técnica central del sistema es la integración de varios mecanismos de recuperación dentro de un único flujo de consulta. La solución combina BM25 para la coincidencia terminológica, embeddings almacenados en Chroma para la similitud semántica, RRF para fusionar ambos rankings y un reranker BGE para priorizar los candidatos más relevantes.

Esta combinación permite abordar consultas que contienen términos concretos, códigos o denominaciones específicas, así como preguntas formuladas mediante paráfrasis o conceptos relacionados. Además, la recuperación puede restringirse mediante filtros documentales y de seguridad almacenados como metadatos.

La evaluación realizada muestra que el reranking mejora de forma significativa la ordenación de las evidencias dentro del escenario analizado, especialmente al situar los fragmentos esperados entre las primeras posiciones del ranking.

### 5.18.4. Generación de respuestas fundamentadas en evidencias

La fase de generación se configura para basar las respuestas en los fragmentos recuperados durante la consulta. Antes de invocar el modelo generativo, el sistema construye un contexto estructurado que incluye las evidencias seleccionadas junto con referencias identificables a sus documentos y secciones de origen.

Las respuestas incorporan referencias como `[S1]`, `[S2]` o `[S3]`, que permiten relacionar las afirmaciones generadas con los fragmentos utilizados como evidencia. De este modo, el sistema no se limita a ofrecer una respuesta textual, sino que facilita revisar la procedencia de la información y valorar su respaldo documental.

### 5.18.5. Solución modular, validada y operable

La arquitectura se organiza en módulos diferenciados para el procesamiento documental, chunking, indexación, recuperación, generación e interacción con el usuario. Esta separación facilita la evolución independiente de los componentes, la configuración de modelos y parámetros, y la incorporación de mejoras futuras.

La solución puede utilizarse mediante línea de comandos para tareas de operación, procesamiento y diagnóstico, así como mediante una interfaz web local para la consulta documental. La exposición temporal mediante ngrok permite realizar demostraciones controladas desde otros dispositivos, sin constituir un despliegue multiusuario o productivo.

Además, el sistema se ha validado mediante pruebas automáticas de componentes y contratos de datos, revisión cualitativa de resultados recuperados y evaluación cuantitativa sobre datasets anotados. Esta combinación permite analizar tanto la corrección técnica de la implementación como la calidad de la recuperación de evidencias.

### 5.18.6. Síntesis de aportaciones

| Aportación                         | Resultado implementado                                                                 | Valor aportado                                                                 |
| ---------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Pipeline documental reproducible   | Procesamiento de PDF, limpieza, estructuración, fragmentación e indexación persistente | Convierte documentación corporativa en conocimiento preparado para su consulta |
| Trazabilidad y procedencia         | Identificadores, hashes, secciones, páginas y metadatos de seguridad                   | Relaciona documentos, fragmentos recuperados y respuestas generadas            |
| Recuperación híbrida con reranking | Integración de BM25, embeddings, Chroma, RRF y reranking BGE                           | Combina recuperación léxica y semántica y mejora la priorización de evidencias |
| Generación fundamentada            | Contexto estructurado con fuentes identificadas y respuestas con referencias           | Facilita revisar la evidencia documental que respalda cada respuesta           |
| Arquitectura modular y operativa   | CLI, interfaz web local, pruebas automatizadas y evaluación de retrieval               | Favorece la mantenibilidad, validación y uso práctico de la solución           |

En conjunto, el trabajo aporta una implementación completa de un sistema RAG documental que integra preparación de conocimiento, recuperación híbrida, generación fundamentada y trazabilidad de las fuentes. La solución constituye una base extensible para futuras mejoras en evaluación, concurrencia, seguridad, despliegue y uso corporativo.

## 5.19. Conclusiones

### 5.19.1. Síntesis del trabajo realizado

Este Trabajo de Fin de Grado ha permitido diseñar, implementar y validar un sistema RAG para la consulta de documentación corporativa en formato PDF mediante lenguaje natural. La solución transforma los documentos en representaciones estructuradas, genera índices léxicos y vectoriales, recupera evidencias mediante un enfoque híbrido y produce respuestas vinculadas con sus fuentes documentales.

El sistema se ha desarrollado como una arquitectura modular que separa la preparación previa del corpus de la consulta interactiva. Como resultado, se han procesado 109 conjuntos documentales y generado 2913 fragmentos indexables, sobre los que se han construido un índice BM25 y una colección vectorial persistente en Chroma. La solución incorpora recuperación híbrida mediante RRF, reranking configurable basado en BGE, generación local mediante Ollama, interfaz web y herramientas de línea de comandos.

En conjunto, el trabajo confirma la viabilidad técnica de aplicar una arquitectura RAG a la consulta de documentación corporativa, con especial atención a la preparación del conocimiento, la trazabilidad de las evidencias y la validación de la recuperación.

### 5.19.2. Grado de cumplimiento de los objetivos

| Bloque de objetivos             | Resultado alcanzado                                                                                                                                                       |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Preparación documental          | Se ha implementado un flujo para extraer, limpiar, estructurar y fragmentar documentos PDF, generando artefactos reutilizables para las fases posteriores.                |
| Trazabilidad y gestión de datos | El sistema conserva identificadores, hashes, secciones, páginas y metadatos de seguridad que permiten relacionar los resultados recuperados con sus documentos de origen. |
| Indexación y recuperación       | Se han integrado BM25, embeddings, Chroma, RRF y reranking para combinar recuperación léxica y semántica.                                                                 |
| Generación fundamentada         | Las respuestas se construyen a partir de evidencias recuperadas y muestran referencias a las fuentes empleadas.                                                           |
| Operación y validación          | La solución dispone de CLI, interfaz web local, pruebas automatizadas, herramientas de diagnóstico y evaluación de retrieval sobre datasets anotados.                     |

Los objetivos principales se han alcanzado dentro del alcance definido para el proyecto. No obstante, la evaluación cuantitativa global del corpus, la gestión multiusuario, la seguridad de acceso y el despliegue productivo permanecen fuera del alcance de esta versión.

### 5.19.3. Conclusiones técnicas

La principal conclusión técnica es que la calidad de un sistema RAG depende de toda la cadena de procesamiento y no únicamente del modelo generativo. La extracción, limpieza y estructuración condicionan la información disponible; el *chunking* define las unidades recuperables; y la recuperación determina el contexto que finalmente recibe el modelo de lenguaje.

La combinación de BM25 y embeddings ha permitido cubrir dos necesidades complementarias: la recuperación de términos, códigos o denominaciones precisas y la localización de información relacionada semánticamente con consultas reformuladas. La fusión mediante RRF integra ambos rankings, mientras que el reranker permite priorizar los candidatos más relevantes antes de construir el contexto evidencial.

La evaluación sobre el dataset del contrato de servicios, compuesto por 43 preguntas, mostró que la configuración híbrida con reranking alcanzó un Hit@3 del 79,07 %, un Hit@5 del 95,35 % y un MRR de 0,568. Estos resultados indican una mejora relevante en la ordenación de las evidencias recuperadas respecto de las configuraciones sin reranking. No obstante, deben interpretarse como resultados asociados al dataset, corpus e hiperparámetros evaluados, y no como una garantía general de rendimiento para cualquier documento o consulta.

La persistencia de artefactos intermedios, índices y metadatos ha facilitado la trazabilidad, el diagnóstico de incidencias y la evolución independiente de los componentes. La modularidad de la arquitectura permite sustituir o ampliar tecnologías concretas sin modificar el flujo completo, siempre que se mantengan los contratos de datos establecidos.

### 5.19.4. Proyección y líneas de evolución

Una primera línea de evolución consiste en ampliar el corpus y admitir formatos adicionales, como documentos Office, archivos de texto, imágenes o documentos escaneados. Esta ampliación requeriría adaptar las fases de extracción y validación, manteniendo la estructura de metadatos y trazabilidad desarrollada.

También sería necesario ampliar los datasets de evaluación con más preguntas, múltiples evidencias válidas por consulta y documentos de distinta naturaleza. Esto permitiría comparar de forma más representativa las configuraciones de BM25, recuperación vectorial, RRF y reranking, así como incorporar métricas específicas para evaluar la calidad final de las respuestas generadas.

Desde el punto de vista operativo, podrían incorporarse mecanismos de actualización incremental del corpus, detección de cambios documentales, versionado de índices y automatización de la reconstrucción de los artefactos afectados. Asimismo, una futura versión podría detectar el hardware disponible y adaptar la ejecución entre CPU y GPU. Aunque el sistema puede funcionar en CPU, una GPU compatible con CUDA resulta recomendable para reducir los tiempos de generación local y reranking en escenarios de consulta interactiva.

La interfaz actual constituye una base funcional para demostraciones y uso local, pero no se ha diseñado como una solución multiusuario. Las consultas se procesan de forma secuencial, por lo que una nueva petición no inicia su recuperación y generación hasta que finaliza la anterior. La evolución hacia un entorno compartido requeriría procesamiento concurrente, gestión de colas, control de sesiones, autenticación, autorización por roles, auditoría de accesos y mecanismos de despliegue escalable.

### 5.19.5. Conclusiones personales

La realización de este trabajo ha permitido comprender de forma práctica el ciclo completo de desarrollo de un sistema RAG, desde la preparación y estructuración de los documentos hasta la recuperación de evidencias y la generación de respuestas. El principal aprendizaje ha sido comprobar que la calidad final depende en gran medida de la calidad del conocimiento procesado y de la capacidad para recuperar el contexto adecuado.

El proyecto también ha permitido profundizar en tecnologías de procesamiento documental, recuperación de información, embeddings, bases de datos vectoriales, reranking, modelos de lenguaje locales y evaluación de sistemas de IA. La integración de estos elementos ha reforzado la capacidad para diseñar soluciones aplicadas a problemas reales de gestión del conocimiento.

Asimismo, el desarrollo ha puesto de manifiesto la importancia de la modularidad, la trazabilidad y la validación. Obtener una respuesta aparentemente correcta no es suficiente: resulta necesario conocer las fuentes utilizadas, verificar el comportamiento de los componentes y diferenciar entre una implementación funcional y una evaluación rigurosa de su rendimiento.

En conjunto, este TFG ha contribuido a consolidar conocimientos técnicos y metodológicos para el desarrollo de sistemas de inteligencia artificial complejos, documentados y orientados a necesidades reales.

## 5.20. Vías de trabajo futuro

El sistema desarrollado constituye una base funcional y modular sobre la que pueden incorporarse nuevas mejoras orientadas a reforzar la calidad documental, la evaluación de la recuperación, la experiencia de uso y la capacidad de operación en escenarios compartidos. Las líneas de trabajo propuestas se han priorizado atendiendo a su impacto sobre la fiabilidad del sistema y a su relación con la arquitectura ya implementada.

La evolución futura debería centrarse, en primer lugar, en disponer de mecanismos que permitan medir de forma reproducible la calidad de la recuperación y de las respuestas. A partir de esta base, sería posible comparar configuraciones, optimizar componentes concretos y extender el sistema hacia contextos de uso más amplios.

### 5.20.1. Automatización y consolidación del conjunto de evaluación

Una de las principales líneas de evolución consiste en desarrollar un flujo semiautomático para generar conjuntos de evaluación a partir de los documentos procesados. Este flujo podría proponer preguntas, respuestas de referencia y fragmentos potencialmente relevantes a partir del contenido estructurado de cada documento.

No obstante, la generación automática no debería considerarse por sí sola como una fuente definitiva de verdad de referencia. Las preguntas y evidencias propuestas tendrían que ser revisadas y validadas por una persona responsable antes de incorporarse al conjunto de evaluación final. De este modo, se podría diferenciar entre un conjunto preliminar de candidatos y un conjunto validado para medir el comportamiento del sistema.

La disponibilidad de un dataset versionado permitiría evaluar de forma sistemática la recuperación léxica, la recuperación vectorial, la fusión híbrida mediante RRF y el reranking. Asimismo, facilitaría el uso de métricas como Hit@k y MRR, además de la comparación entre distintas configuraciones de modelos, parámetros y estrategias de recuperación.

### 5.20.2. Mejora del procesamiento documental y del tratamiento de tablas

La calidad de la recuperación depende en gran medida de la calidad del contenido procesado antes de la indexación. Por este motivo, una futura ampliación consistiría en incorporar controles automáticos sobre los artefactos generados durante la extracción y limpieza documental.

Estos controles podrían detectar documentos vacíos, textos excesivamente breves, errores de codificación, estructuras de encabezados incoherentes, pérdida de contenido relevante o tablas incompletas. Su objetivo sería identificar documentos que requieran revisión antes de incorporarse a los índices del sistema.

Las tablas constituyen un caso especialmente relevante, ya que pueden contener información estructurada que pierde significado cuando se fragmenta incorrectamente. Como línea de mejora, sería conveniente evaluar comparativamente diferentes representaciones de tablas, tanto en formato textual como en formato Markdown, utilizando preguntas reales asociadas a su contenido.

Además, el proceso de chunking podría reforzarse para evitar dividir filas de una misma tabla. Cuando el tamaño lo permita, una tabla debería mantenerse como una unidad coherente dentro de un mismo fragmento. En el caso de tablas extensas, una alternativa consistiría en dividirlas por grupos de filas, repitiendo las cabeceras necesarias y conservando metadatos que permitan identificar la tabla, la sección y el rango de filas correspondiente.

Esta mejora permitiría preservar la relación entre cabeceras, columnas y valores, reduciendo el riesgo de recuperar fragmentos con datos aislados o difíciles de interpretar.

### 5.20.3. Experimentación con normalización para recuperación léxica

Otra línea de trabajo consiste en analizar el efecto de técnicas de normalización lingüística sobre la recuperación BM25. Entre estas técnicas podrían evaluarse la lematización, el stemming o la normalización de variantes ortográficas y morfológicas.

Estas transformaciones no deberían aplicarse directamente sobre el contenido limpio utilizado para generación o embeddings, ya que podrían reducir la legibilidad del texto o alterar nombres propios, códigos internos, siglas y terminología específica del ámbito empresarial. Su aplicación tendría mayor sentido en una representación específica para recuperación léxica, como el campo `content_for_bm25`.

La utilidad de estas técnicas debería comprobarse mediante el conjunto de evaluación, comparando el rendimiento de BM25 con y sin normalización. De esta forma, la decisión de incorporar stemming o lematización se basaría en resultados observables sobre el corpus real, evitando introducir transformaciones que no aporten mejoras significativas.

### 5.20.4. Sistema de retroalimentación y mejora continua

La interfaz podría incorporar un mecanismo mediante el cual los usuarios indiquen si una respuesta ha resultado incorrecta, incompleta o poco útil. Este feedback permitiría registrar casos reales de fallo y convertirlos en información útil para la mejora continua del sistema.

Cada incidencia podría almacenar la pregunta original, la respuesta generada, los fragmentos recuperados, las fuentes mostradas, la configuración utilizada y el motivo indicado por la persona usuaria. Tras una revisión por parte del equipo responsable, estos casos podrían clasificarse según su origen: fallo de extracción, chunking, recuperación, generación o presentación de la respuesta.

Los casos validados podrían incorporarse progresivamente al conjunto de evaluación y transformarse en pruebas de regresión. De este modo, una mejora futura del sistema podría verificarse frente a errores ya detectados, evitando que cambios en prompts, índices o parámetros degraden comportamientos previamente aceptados.

### 5.20.5. Optimización del rendimiento de la recuperación

La recuperación BM25 y la recuperación basada en embeddings son procesos independientes que pueden ejecutarse de forma concurrente. Por tanto, una mejora técnica razonable consistiría en paralelizar ambas búsquedas durante la fase de consulta.

Esta modificación podría reducir la latencia percibida por el usuario, especialmente cuando el corpus crezca o se utilicen servicios externos para generar embeddings. No obstante, su impacto debería medirse junto con el coste temporal del reranking y de la generación de la respuesta, ya que estas etapas también influyen en el tiempo total de consulta.

Otra posible mejora consiste en desacoplar el reranker mediante una interfaz de proveedor intercambiable. Esto permitiría comparar el modelo BGE ejecutado localmente con servicios de reranking ofrecidos mediante API. Una solución basada en API podría facilitar la operación en escenarios con mayor carga, mientras que el reranking local mantiene mayor control sobre la ejecución y la información procesada.

La selección entre ambas alternativas debería considerar calidad de resultados, latencia, coste, privacidad, disponibilidad y recursos de infraestructura.

### 5.20.6. Seguridad frente a instrucciones maliciosas

El uso de documentos como fuente de contexto hace recomendable incorporar medidas específicas frente a ataques de *prompt injection* directo o indirecto. Un documento recuperado podría contener instrucciones diseñadas para alterar el comportamiento del modelo generativo, por lo que el contenido documental debe tratarse como información de referencia y no como instrucciones de ejecución.

Como mejora futura, el sistema podría reforzar la separación entre instrucciones del sistema, consulta del usuario y contenido recuperado. Asimismo, podrían incorporarse delimitadores explícitos, filtros para detectar patrones sospechosos y validaciones que impidan que el modelo interprete fragmentos documentales como órdenes que deban seguirse.

Estas medidas deberían complementarse con pruebas de seguridad que incluyan documentos y consultas diseñados para comprobar la resistencia del sistema ante instrucciones conflictivas, intentos de extracción de información no autorizada o manipulación del contexto recuperado.

### 5.20.7. Evolución de la interfaz de usuario

La interfaz actual permite consultar el sistema y visualizar la respuesta generada junto con las fuentes recuperadas. Como evolución futura, podría rediseñarse mediante herramientas de prototipado y diseño asistido, como Stitch, para mejorar la claridad visual, la organización de la conversación y la accesibilidad de la información mostrada.

Más allá de la mejora estética, una ampliación especialmente útil consistiría en incorporar filtros de consulta. Estos filtros podrían permitir limitar la búsqueda por documento, sección, tipo documental, fecha, nivel de seguridad u otros metadatos disponibles en el corpus.

También sería conveniente mejorar la presentación de las fuentes, permitiendo desplegar los fragmentos recuperados, consultar sus metadatos y distinguir con claridad entre la respuesta generada y la evidencia documental que la respalda. Estas mejoras facilitarían una interacción más transparente y reforzarían la capacidad del usuario para comprobar la procedencia de la información.

### 5.20.8. Soporte para uso simultáneo por varios usuarios

La arquitectura actual está orientada a ejecución local y demostración funcional. Una evolución hacia un escenario de uso compartido requeriría adaptar el sistema para gestionar consultas simultáneas de varios usuarios.

Esta ampliación implicaría incorporar mecanismos de concurrencia, gestión de sesiones, control de recursos y límites de uso. También sería necesario integrar autenticación y autorización, de forma que cada usuario solo pudiera consultar la documentación para la que disponga de permisos.

En un contexto empresarial, esta evolución debería complementarse con auditoría de accesos, registro de actividad, protección de secretos, control de errores y una estrategia de despliegue estable. La interfaz actual y la integración temporal mediante ngrok podrían servir como punto de partida para definir los requisitos funcionales de esta futura arquitectura.

### 5.20.9. Priorización de las líneas futuras

La evolución propuesta puede organizarse en diferentes horizontes de desarrollo:

| Línea de trabajo                                                        | Objetivo principal                                                                | Prioridad propuesta |
| ----------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ------------------- |
| Generación semiautomática y validación humana del dataset de evaluación | Medir la calidad de retrieval y generación de forma reproducible                  | Corto plazo         |
| Evaluación del tratamiento de tablas y mejora de chunking               | Preservar contexto estructurado y mejorar la recuperación de información tabular  | Corto plazo         |
| Controles de calidad documental                                         | Detectar errores de extracción, limpieza y codificación antes de indexar          | Corto plazo         |
| Experimentación con normalización para BM25                             | Determinar si la lematización o el stemming mejoran la recuperación léxica        | Corto plazo         |
| Sistema de feedback y pruebas de regresión                              | Convertir incidencias reales en conocimiento reutilizable para mejorar el sistema | Medio plazo         |
| Paralelización de BM25 y embeddings                                     | Reducir la latencia de consulta                                                   | Medio plazo         |
| Comparación entre reranking local y mediante API                        | Seleccionar una solución adecuada según calidad, coste y operación                | Medio plazo         |
| Mitigación de *prompt injection*                                        | Reforzar la seguridad del contexto documental y la generación                     | Medio plazo         |
| Evolución visual de la interfaz y filtros por metadatos                 | Mejorar usabilidad, transparencia y control de las consultas                      | Medio plazo         |
| Arquitectura multiusuario con autenticación y autorización              | Adaptar el sistema a escenarios de acceso compartido                              | Largo plazo         |

## 5.21. Referencias

Se adopta el estilo IEEE numerado. Las referencias académicas fundamentan los conceptos y técnicas empleados en el desarrollo del sistema, mientras que las fuentes web corresponden a la documentación oficial de las tecnologías, bibliotecas y servicios integrados en el proyecto. La evidencia relativa al comportamiento específico del sistema desarrollado procede del código fuente, las pruebas y los artefactos generados durante su ejecución.

[1] N. Gentile, “MEJORO mi EMPRESA usando IA: Chatbots, LLM, RAG y mucho más!,” YouTube, 2025. [En línea]. Disponible en: https://www.youtube.com/watch?v=W2YwMuxzyJY.

[2] A. Vaswani *et al*., “Attention Is All You Need,” en *Advances in Neural Information Processing Systems 30*, 2017, pp. 5998–6008. [En línea]. Disponible en: https://proceedings.neurips.cc/paper/7181-attention-is-all-you-need.

[3] P. Lewis *et al*., “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,” en *Advances in Neural Information Processing Systems 33*, 2020, pp. 9459–9474. [En línea]. Disponible en: https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html.

[4] D. Candal Ventureira, “Tema 3.3: Generación aumentada por recuperación (RAG) y agentes,” materiales docentes de la asignatura Minería de Textos, 4.º curso del Grado en Inteligencia Artificial, Universidade de Vigo, 2026. [Material docente no publicado].

[5] S. Robertson y H. Zaragoza, “The Probabilistic Relevance Framework: BM25 and Beyond,” *Foundations and Trends in Information Retrieval*, vol. 3, n.º 4, pp. 333–389, 2009, doi: 10.1561/1500000019.

[6] M. Fernández Gavilanes, “Tema 4: Modelos de Recuperación de Información Clásicos — Parte 3 — Modelo probabilístico,” materiales docentes de la asignatura Recuperación de Información, 4.º curso del Grado en Inteligencia Artificial, Universidade de Vigo, 30 oct. 2025. [Material docente no publicado].

[7] V. Karpukhin *et al*., “Dense Passage Retrieval for Open-Domain Question Answering,” en *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP)*, 2020, pp. 6769–6781, doi: 10.18653/v1/2020.emnlp-main.550.

[8] G. V. Cormack, C. L. A. Clarke y S. Buettcher, “Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods,” en *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval*, 2009, pp. 758–759, doi: 10.1145/1571941.1572114.

[9] R. Nogueira y K. Cho, “Passage Re-ranking with BERT,” *arXiv preprint arXiv:1901.04085*, 2019. [En línea]. Disponible en: https://arxiv.org/abs/1901.04085.

[10] OpenAI, “Responses API Reference.” [En línea]. Disponible en: https://platform.openai.com/docs/api-reference/responses.

[11] OpenAI, “Images and Vision.” [En línea]. Disponible en: https://platform.openai.com/docs/guides/images-vision.

[12] OpenAI, “text-embedding-3-large Model.” [En línea]. Disponible en: https://platform.openai.com/docs/models/text-embedding-3-large.

[13] Chroma, “Manage Collections.” [En línea]. Disponible en: https://docs.trychroma.com/docs/collections/manage-collections.

[14] Beijing Academy of Artificial Intelligence, “BAAI/bge-reranker-v2-m3,” *Hugging Face*. [En línea]. Disponible en: https://huggingface.co/BAAI/bge-reranker-v2-m3.

[15] FlagOpen, “FlagEmbedding: Retrieval and Retrieval-Augmented LLMs,” GitHub. [En línea]. Disponible en: https://github.com/FlagOpen/FlagEmbedding.

[16] Ollama, “Generate a Chat Message.” [En línea]. Disponible en: https://docs.ollama.com/api/chat.

[17] Artifex Software, Inc., “PyMuPDF Documentation: Tutorial.” [En línea]. Disponible en: https://pymupdf.readthedocs.io/en/latest/tutorial.html.

[18] D. Brown, “rank_bm25: A Collection of BM25 Algorithms in Python,” GitHub. [En línea]. Disponible en: https://github.com/dorianbrown/rank_bm25.

[19] Python Software Foundation, “http.server — HTTP Servers,” *Python 3.11.15 Documentation*. [En línea]. Disponible en: https://docs.python.org/3.11/library/http.server.html.

[20] ngrok, “Secure Tunnels.” [En línea]. Disponible en: https://ngrok.com/docs/guides/share-localhost/tunnels.

[21] Python Software Foundation, “unittest — Unit Testing Framework,” *Python 3.11.15 Documentation*. [En línea]. Disponible en: https://docs.python.org/3.11/library/unittest.html.

[22] InfiniFlow, “RAGFlow,” GitHub. [En línea]. Disponible en: https://github.com/infiniflow/ragflow.

## 5.22. Anexos

Los anexos permiten reunir material complementario que facilite la comprension y la reproduccion del trabajo sin interrumpir el desarrollo principal de la memoria. La siguiente relacion constituye unicamente una plantilla orientativa: cada anexo debera seleccionarse, completarse y revisarse manualmente antes de considerarse parte de la version definitiva.

| Anexo orientativo | Posible contenido | Estado |
| --- | --- | --- |
| Anexo A. Estructura resumida del repositorio | Vista simplificada de los directorios y componentes relevantes del proyecto. | [Pendiente: incorporar contenido definitivo y verificar que no contiene informacion sensible.] |
| Anexo B. Comandos principales de instalacion, indexacion y consulta | Seleccion revisada de comandos necesarios para reproducir los flujos principales. | [Pendiente: incorporar contenido definitivo y verificar que no contiene informacion sensible.] |
| Anexo C. Ejemplos de documentos procesados y fragmentos generados | Muestras anonimizadas y autorizadas de representaciones documentales y chunks. | [Pendiente: incorporar contenido definitivo y verificar que no contiene informacion sensible.] |
| Anexo D. Casos de prueba y resultados de recuperacion | Casos verificables y resultados seleccionados de la evaluacion tecnica. | [Pendiente: incorporar contenido definitivo y verificar que no contiene informacion sensible.] |
| Anexo E. Diagramas adicionales de arquitectura, diseno o ciclo de datos | Figuras complementarias que no resulten imprescindibles en el cuerpo principal. | [Pendiente: incorporar contenido definitivo y verificar que no contiene informacion sensible.] |
| Anexo F. Capturas de la interfaz web | Capturas seleccionadas de la ejecucion local o demostrativa de la interfaz. | [Pendiente: incorporar contenido definitivo y verificar que no contiene informacion sensible.] |
| Anexo G. Configuracion de ejemplo sin credenciales ni datos sensibles | Plantilla de configuracion con nombres de parametros y valores ficticios o neutralizados. | [Pendiente: incorporar contenido definitivo y verificar que no contiene informacion sensible.] |

Como modelo de referencia cruzada desde el cuerpo de la memoria puede emplearse la formula: "La estructura detallada del repositorio se incluye en el Anexo A." Esta referencia solo debera conservarse cuando el anexo citado exista en la version final y su denominacion coincida con la utilizada en el texto.