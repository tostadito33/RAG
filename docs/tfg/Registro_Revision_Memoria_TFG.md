# Registro de revisión de la memoria del TFG

## Apartado 5.11. Arquitectura

**Estado de revisión:** redactado y alineado con los requisitos implementados del apartado 5.13 y con el estado verificable del repositorio.

**Evidencias principales utilizadas:**

- `AGENTS.md`, para contratos estables, mapa de módulos, comandos y límites de alcance.
- `docs/00_mapa_y_trazabilidad_del_proyecto.md`, para flujos offline/online, artefactos, módulos y dependencias críticas.
- `docs/tfg/Auditoria_Memoria_TFG.md`, para riesgos de precisión sobre formatos, agentes, permisos, ngrok y evaluación.
- `docs/tfg/Pendientes_Memoria_TFG.md`, para información no verificable que no se debía completar por inferencia.
- `docs/tfg/Memoria_TFG.md`, apartados 5.7, 5.8, 5.9, 5.10 y 5.13.
- Documentación técnica `docs/01_extraccion_y_limpieza.md` a `docs/09_interfaz_web_y_exposicion_remota.md`.
- Módulos `src/cli.py`, `src/config.py`, `src/extraccion_limpieza/`, `src/chunking/`, `src/indexing/bm25/`, `src/indexing/embeddings/`, `src/retrieval/hybrid/` y `src/generation/ollama/`.
- Tests `tests/test_processor.py`, `tests/test_chunking.py`, `tests/test_bm25_indexing.py`, `tests/test_embedding_indexing.py`, `tests/test_hybrid_retrieval.py`, `tests/test_ollama_generation.py`, `tests/test_chat_ui.py` y `tests/test_ngrok_tunnel.py`.
- Artefactos `outputs/*/document_raw.md`, `document_limpio.md`, `document_metadata.json`, `chunks.json`, `data/indexes/bm25/bm25_stats.json` y `data/indexes/chroma/embedding_index_stats.json`.

**Decisiones arquitectónicas documentadas:**

- Se estructuró la arquitectura en dos flujos: offline para preparación e indexación, y online para consulta, recuperación y generación.
- Se trató `chunks.json` como interfaz principal entre procesamiento documental e indexación.
- Se mantuvo la separación entre BM25 y Chroma/OpenAI embeddings, explicando que la combinación se produce en retrieval mediante RRF.
- Se describió el reranking BGE como componente implementado y configurable, pero sin atribuirle mejoras cuantitativas no evaluadas.
- Se describió la generación como consumidora de resultados híbridos, no de PDFs ni de Markdown bruto.
- Se consideró la UI local como capa de presentación y ngrok como exposición temporal opcional.
- Se mantuvo la seguridad en el plano de metadatos y filtros, sin presentarla como autenticación o autorización completa.

**Funcionalidades parciales o fuera de alcance:**

- Parciales: evaluación cuantitativa por falta de dataset estable, ngrok por depender de instalación externa, trazabilidad por página cuando los chunks tienen `pages` vacío, observabilidad operativa y sincronización automática entre índices.
- Fuera de alcance: agentes de tickets, consultas a bases de datos corporativas, enrutamiento multiagente, autenticación por usuario, sesiones, roles, auditoría individual de accesos, despliegue productivo e ingesta multiformato.

**Figuras o tablas creadas o pendientes:**

- Creada tabla de componentes, responsabilidades, entradas, salidas y estado dentro del apartado 5.11.
- Creada tabla de fases del flujo offline con entradas, salidas, responsable y relación posterior.
- Añadido marcador de figura arquitectónica en 5.11.6.
- Creado archivo fuente Mermaid `docs/tfg/figures/arquitectura_rag_general.mmd`.

**Relación con futuros apartados:**

- **5.12 Tecnologías:** 5.11 menciona tecnologías solo cuando delimitan responsabilidades; el detalle de productos de terceros debe quedar para 5.12.
- **5.14 Diseño del software:** 5.11 evita entrar en clases, métodos y diagramas internos exhaustivos; esos detalles corresponden al diseño estático y dinámico.
- **5.15 Gestión de datos e información:** 5.11 identifica los artefactos persistidos; 5.15 deberá profundizar en formatos, contratos, metadatos y ciclo de vida de datos.
- **5.16 Pruebas:** 5.11 clasifica validación y evaluación como componentes arquitectónicos parciales; 5.16 deberá aportar comandos ejecutados, resultados y límites de las pruebas.

## Apartado 5.12. Tecnologías e integración de productos de terceros

**Estado de revisión:** redactado y alineado con la arquitectura del apartado 5.11 y con los requisitos del apartado 5.13, verificando cada tecnología frente a código, configuración, dependencias y artefactos locales.

**Evidencias principales utilizadas:**

- `AGENTS.md`, para contratos estables, límites de alcance, comandos y reglas de documentación.
- `docs/00_mapa_y_trazabilidad_del_proyecto.md`, para mapa de tecnologías, componentes externos, flujos y estados parciales.
- `docs/tfg/Auditoria_Memoria_TFG.md`, `Pendientes_Memoria_TFG.md` y `Guia_Redaccion_Memoria_TFG.md`, para riesgos de sobreafirmación y estilo académico.
- `docs/01_extraccion_y_limpieza.md` a `docs/09_interfaz_web_y_exposicion_remota.md`, para contraste técnico por fase.
- `docs/tfg/Memoria_TFG.md`, especialmente los apartados 5.9, 5.11 y 5.13 ya revisados.
- `requirements.txt`, `.env.example` y ausencia de `pyproject.toml`, para dependencias y configuración verificables.
- `src/config.py`, `src/cli.py`, `src/extraccion_limpieza/`, `src/chunking/chunker.py`, `src/indexing/bm25/`, `src/indexing/embeddings/`, `src/retrieval/hybrid/` y `src/generation/ollama/`.
- `data/indexes/bm25/bm25_config.json`, `data/indexes/bm25/bm25_stats.json`, `data/indexes/chroma/embedding_index_config.json` y `data/indexes/chroma/embedding_index_stats.json`.
- Tests de BM25, embeddings, retrieval híbrido, reranking, generación, interfaz web y ngrok.

**Tecnologías y modelos verificados:**

- Python como lenguaje común del sistema, con ejecución modular mediante CLI basada en `argparse`.
- Configuración mediante `python-dotenv` y variables documentadas en `.env.example`.
- PyMuPDF (`fitz`) para operaciones sobre PDF y preparación de páginas.
- OpenAI Responses API para extracción por página y limpieza/canonicalización documental.
- Pydantic y Tenacity como soporte de validación y robustez en llamadas externas.
- Chunking propio basado en Markdown y reglas heurísticas, sin modelo neuronal de segmentación.
- `rank-bm25` con `BM25Okapi` y fallback local `LocalBM25Okapi`.
- OpenAI embeddings con modelo `text-embedding-3-large` y 3072 dimensiones en la configuración/artefactos inspeccionados.
- ChromaDB como base vectorial persistente local.
- Reciprocal Rank Fusion implementado internamente para fusionar rankings.
- FlagEmbedding con modelo configurable `BAAI/bge-reranker-v2-m3` para reranking local.
- Ollama como servicio local de generación mediante `/api/chat`.
- Interfaz web local con `ThreadingHTTPServer`, HTML, CSS y JavaScript nativo.
- ngrok como túnel opcional de demostración.
- `unittest` como tecnología de pruebas.

**Componentes parciales, experimentales o fuera de alcance:**

- ngrok se clasificó como integrado parcialmente, porque el código y tests existen, pero depende de instalación y configuración externas.
- El modelo operativo final de Ollama no se fijó como hecho cerrado: se indicó que es configurable, que `.env.example` propone `llama3.1:8b` y que el código contiene valores por defecto alternativos.
- El reranking BGE se describió como integrado, pero su mejora cuantitativa quedó pendiente de validación experimental por falta de dataset estable.
- `tiktoken` no se presentó como tecnología consolidada porque aparece como import opcional en chunking, pero no en `requirements.txt`.
- OCR local independiente, ingesta no PDF y despliegue productivo multiusuario se marcaron como fuera de alcance o no implementados.

**Dependencias externas y limitaciones identificadas:**

- OpenAI introduce dependencia de credenciales, coste, latencia, disponibilidad y consideraciones de privacidad para extracción, limpieza y embeddings.
- Chroma requiere coherencia entre colección, modelo de embeddings, dimensiones y chunks indexados.
- FlagEmbedding, PyTorch y Transformers introducen descarga de modelo, consumo de memoria y posible dependencia de CPU/GPU local.
- Ollama requiere servidor local o compatible, modelo disponible y recursos suficientes del entorno.
- ngrok requiere binario instalado, configuración externa y proceso local activo; no equivale a despliegue productivo.
- Los índices BM25 y Chroma deben reconstruirse cuando cambian chunks, campos indexables, modelos o dimensiones.

**Decisiones tecnológicas justificadas:**

- Recuperación híbrida frente a recuperación exclusivamente léxica o semántica, por complementar coincidencia exacta y similitud conceptual.
- Uso de ChromaDB frente a implementar una base vectorial desde cero, para concentrar el trabajo en contratos, trazabilidad y recuperación.
- Uso de Markdown estructurado como representación intermedia entre PDF y chunking, por auditabilidad y desacoplamiento.
- Separación entre procesamiento offline e interacción online para reducir coste y latencia en consulta.
- Uso de RRF para fusionar rankings heterogéneos sin sumar puntuaciones incompatibles.
- Uso de modelos locales o servicios locales para generación/reranking cuando procede, manteniendo OpenAI en las fases donde está realmente integrado.

**Relación con otros apartados:**

- **5.11 Arquitectura:** 5.12 detalla las tecnologías que materializan los componentes descritos en la arquitectura, sin repetir el diseño de flujos completo.
- **5.14 Diseño del software:** 5.12 evita bajar al nivel de clases, métodos y diagramas internos, que corresponde a diseño estático y dinámico.
- **5.15 Gestión de datos e información:** 5.12 identifica tecnologías que producen o consumen artefactos; 5.15 deberá profundizar en formatos, ciclo de vida y contratos de datos.
- **5.16 Pruebas llevadas a cabo:** 5.12 menciona `unittest` y pruebas disponibles, pero deja resultados de ejecución, cobertura y límites para el apartado de pruebas.
- **5.17 Manual de usuario:** 5.12 delimita tecnologías de operación local, CLI, Ollama y ngrok; 5.17 deberá transformarlas en instrucciones de uso.

## Apartado 5.13. Especificación y análisis de requisitos

**Estado de revisión:** redactado y alineado con el estado verificable del repositorio.

**Evidencias principales utilizadas:**

- `AGENTS.md`, para contratos estables, módulos implementados y límites explícitos.
- `docs/00_mapa_y_trazabilidad_del_proyecto.md`, para mapa de fases, artefactos, tecnologías, comandos y limitaciones.
- `docs/tfg/Auditoria_Memoria_TFG.md`, para riesgos de precisión y apartados pendientes.
- `docs/tfg/Pendientes_Memoria_TFG.md`, para información no verificable que no debe inventarse.
- `docs/01_extraccion_y_limpieza.md` a `docs/09_interfaz_web_y_exposicion_remota.md`, para contraste técnico por fase.
- `src/cli.py`, `src/config.py`, `src/extraccion_limpieza/`, `src/chunking/chunker.py`, `src/indexing/bm25/`, `src/indexing/embeddings/`, `src/retrieval/hybrid/` y `src/generation/ollama/`.
- `tests/`, especialmente pruebas de chunking, BM25, embeddings, retrieval híbrido, reranking, generación, chat UI y ngrok.
- `data/indexes/bm25/bm25_stats.json` y `data/indexes/chroma/embedding_index_stats.json`, como evidencia local de índices generados.

**Decisiones de redacción:**

- Se formularon requisitos funcionales verificables con identificador `RF`, nombre, descripción, prioridad, evidencia y limitaciones.
- Se separaron requisitos no funcionales con identificador `RNF`, distinguiendo implementación verificada, cobertura parcial y ausencia de evidencia suficiente.
- Se incluyó una tabla de trazabilidad final con los estados exigidos por la petición.
- Se evitó presentar como implementados los agentes de tickets, consultas a bases de datos, sistemas multiagente, autenticación por usuario, despliegue productivo e ingesta multiformato.
- Se describió la seguridad como metadata documental y filtrado por `max_security_level`, no como autorización corporativa completa.
- Se consideró ngrok como exposición temporal de demostración, no como despliegue.
- Se trató la evaluación como infraestructura disponible, pero parcial por ausencia de dataset estable versionado.

**Limitaciones identificadas:**

- No hay historial Git disponible en la carpeta inspeccionada.
- No se ha localizado dataset estable bajo `data/evaluation/`.
- No existen resultados experimentales finales que permitan cuantificar calidad global, impacto del reranking o tiempos de consulta.
- No hay evidencia de validación con usuarios finales.
- La política real de niveles A-D no puede cerrarse sin confirmación externa.
- El modelo operativo final de Ollama y el estado de ngrok dependen del entorno local.

**Pendientes:**

- Validar con el autor si la tabla de requisitos refleja prioridades reales del proyecto o si deben ajustarse.
- Aportar, si existen, evidencias externas de planificación, pruebas manuales, evaluación o requisitos empresariales no presentes en el repositorio.
- Confirmar política de seguridad documental y tratamiento de documentos sensibles.
- Incorporar resultados reales de ejecución de tests y pruebas manuales cuando se redacte el apartado 5.16.

**Relación con futuros apartados:**

- **5.11 Arquitectura:** el apartado 5.13 fija qué capacidades debe cubrir la arquitectura, pero evita desarrollar diagramas o diseño interno en detalle.
- **5.14 Diseño del software:** los requisitos identificados servirán como base para justificar módulos, contratos, flujos dinámicos y decisiones de diseño.
- **5.15 Gestión de datos e información:** los requisitos de trazabilidad, metadatos, chunks e índices se conectan directamente con la descripción de artefactos y persistencia.
- **5.16 Pruebas llevadas a cabo:** los requisitos parciales de evaluación, robustez, seguridad y rendimiento deben contrastarse con tests ejecutados, pruebas manuales y resultados verificables.

## Apartado 5.14. Diseño del software

**Estado de revisión:** redactado y alineado con los apartados 5.11, 5.12 y 5.13, diferenciando diseño interno de arquitectura general, inventario tecnológico y resultados de pruebas.

**Evidencias principales utilizadas:**

- `AGENTS.md`, para contratos estables, mapa de módulos y límites de alcance.
- `docs/00_mapa_y_trazabilidad_del_proyecto.md`, para flujos offline/online, artefactos, módulos y funcionalidades parciales.
- `docs/tfg/Auditoria_Memoria_TFG.md`, `Pendientes_Memoria_TFG.md` y `Guia_Redaccion_Memoria_TFG.md`, para riesgos de precisión y estructura exigida.
- `docs/tfg/Memoria_TFG.md`, especialmente 5.11, 5.12 y 5.13.
- Documentación técnica `docs/01_extraccion_y_limpieza.md` a `docs/09_interfaz_web_y_exposicion_remota.md`.
- `src/cli.py`, `src/config.py`, `src/extraccion_limpieza/`, `src/chunking/chunker.py`, `src/indexing/bm25/`, `src/indexing/embeddings/`, `src/retrieval/hybrid/`, `src/generation/ollama/`.
- `requirements.txt`, `.env.example`, tests bajo `tests/` y artefactos `outputs/*/document_metadata.json`, `outputs/*/chunks.json`, `data/indexes/bm25/*.json`, `data/indexes/chroma/embedding_index_*.json`.

**Módulos y flujos documentados:**

- Configuración global y específica por fase.
- CLI principal y CLI híbrida de recuperación/generación.
- Extracción y limpieza documental con `DocumentProcessor`.
- Metadatos, seguridad A-D y registro por SHA-256.
- Chunking heurístico sobre Markdown limpio.
- Indexación BM25 y recuperación léxica.
- Embeddings OpenAI, persistencia Chroma y recuperación vectorial.
- Recuperación híbrida, filtros, RRF y reranking BGE.
- Construcción de contexto evidencial y generación con Ollama.
- Interfaz web local, endpoint `/api/answer` y ngrok opcional.
- Diagnóstico, evaluación con dataset externo y pruebas unitarias.

**Decisiones de diseño documentadas:**

- Separación entre procesamiento offline e interacción online.
- Modularidad por fases y separación entre lógica principal, CLI, configuración y persistencia.
- Uso de artefactos intermedios como contratos entre fases.
- Reutilización de metadatos para trazabilidad, filtros y fuentes.
- Separación entre BM25, embeddings, fusión RRF y reranking.
- Preservación de `chunk_id` como clave de fusión entre índices.
- Diferenciación de `content`, `content_for_bm25` y `content_for_embedding`.
- Generación desacoplada de PDFs y Markdown, consumiendo solo resultados de retrieval.
- Observabilidad local mediante logs, warnings, estadísticas de índice y `last_diagnostics`.

**Elementos parciales o no localizados:**

- No se localizó ingesta funcional no PDF.
- No se localizó autenticación, autorización por usuario, sesiones, roles ni auditoría individual.
- No se localizó `src/agents/` funcional, enrutamiento multiagente, agente de tickets ni consultas SQL corporativas.
- No se localizó actualización incremental automática de índices ni manifest global de coherencia entre outputs, BM25 y Chroma.
- La evaluación cuantitativa está implementada como herramienta, pero falta dataset estable observado.
- ngrok sigue clasificado como exposición temporal parcial, dependiente de instalación externa.
- La mejora cuantitativa del reranking no se afirmó por falta de benchmark versionado.

**Diagramas creados o pendientes:**

- Creado `docs/tfg/figures/diseno_modulos_pipeline_rag.mmd`, diagrama estático de módulos, artefactos y relaciones.
- Creado `docs/tfg/figures/secuencia_consulta_rag_hibrida.mmd`, diagrama de secuencia del flujo de consulta.
- En la memoria se han dejado marcadores de figura para insertar las versiones renderizadas en el documento final.

**Relación con apartados posteriores:**

- **5.15 Gestión de datos e información:** 5.14 identifica contratos y estructuras, pero deja el ciclo de vida, formatos y gestión de datos para 5.15.
- **5.16 Pruebas llevadas a cabo:** 5.14 menciona validaciones y tests solo como mecanismos de diseño; los resultados de ejecución, cobertura y pruebas manuales corresponden a 5.16.
- **5.17 Manual de usuario:** 5.14 describe puntos de entrada y flujos internos; 5.17 deberá convertirlos en instrucciones de instalación, ejecución y uso.

## Apartado 5.15. Gestion de datos e informacion

**Estado de revision:** redactado y alineado con los apartados 5.11, 5.12, 5.13 y 5.14, centrado en ciclo de vida de datos, metadatos, persistencia, trazabilidad, reprocesamiento y limites de seguridad verificables.

**Evidencias principales utilizadas:**

- `AGENTS.md`, para contratos estables (`document_raw.md`, `document_limpio.md`, `document_metadata.json`, `chunks.json`), campos de chunks y limites de alcance.
- `docs/00_mapa_y_trazabilidad_del_proyecto.md`, para mapa de artefactos, conteos observados, indices BM25/Chroma y flujo offline/online.
- `docs/tfg/Auditoria_Memoria_TFG.md`, `Pendientes_Memoria_TFG.md`, `Registro_Revision_Memoria_TFG.md` y `Guia_Redaccion_Memoria_TFG.md`.
- `docs/tfg/Memoria_TFG.md`, especialmente apartados 5.11 a 5.14.
- Documentacion tecnica `docs/01_extraccion_y_limpieza.md` a `docs/09_interfaz_web_y_exposicion_remota.md`.
- Modulos `src/config.py`, `src/cli.py`, `src/extraccion_limpieza/`, `src/chunking/chunker.py`, `src/indexing/bm25/`, `src/indexing/embeddings/`, `src/retrieval/hybrid/` y `src/generation/ollama/`.
- Artefactos reales bajo `outputs/`, `outputs/document_registry.json`, `data/indexes/bm25/`, `data/indexes/chroma/`, `.env.example` y `tests/`.

**Datos y artefactos documentados:**

- PDFs originales como entrada documental.
- `document_raw.md` como texto extraido.
- `document_limpio.md` como Markdown limpio y normalizado.
- `document_metadata.json` como metadatos documentales, calidad, seguridad y estado de fases.
- `outputs/document_registry.json` como registro por SHA-256.
- `chunks.json` como contrato central de recuperacion.
- `content`, `content_for_bm25` y `content_for_embedding` como representaciones diferenciadas.
- `data/indexes/bm25/` como persistencia lexica.
- `data/indexes/chroma/` como persistencia vectorial.
- Configuraciones y estadisticas de indices BM25 y embeddings.
- Resultados transitorios de recuperacion, fusion, reranking, contexto de evidencias y respuesta final.

**Metadatos verificables:**

- Metadatos de documento: `document_id`, `source_file`, `normalized_name`, `original_path`, `output_dir`, `file_hash_sha256`, `file_size_bytes`, `page_count`, seguridad, extraccion, limpieza, calidad y chunking.
- Metadatos de registro: `document_id`, `file_hash_sha256`, `source_file`, `output_dir`, `status`, `processed_at` y `security_level`.
- Metadatos de chunk: `chunk_id`, `document_id`, `source_file`, `file_hash_sha256`, `pages`, `section_path`, `security_level`, `security_level_id`, `token_count`, `char_count` y `should_index`.
- Metadatos de recuperacion y generacion: puntuaciones, rangos, recuperador, fusion, reranking, etiquetas de fuente y referencias `[S1]`, `[S2]`.

**Mecanismos de persistencia:**

- Salidas por documento en `outputs/<documento>/`.
- Registro documental global en `outputs/document_registry.json`.
- Persistencia BM25 mediante `bm25_index.pkl`, `bm25_chunks.json`, `bm25_config.json` y `bm25_stats.json`.
- Persistencia vectorial mediante Chroma, `chroma.sqlite3`, archivos internos HNSW y ficheros `embedding_index_config.json` y `embedding_index_stats.json`.
- Configuracion por variables de entorno documentadas en `.env.example`, sin credenciales reales.

**Actualizacion o reprocesamiento:**

- Deteccion de duplicados exactos por SHA-256 y control mediante registro documental.
- Reprocesamiento por fases: extraccion, chunking, reconstruccion BM25 y actualizacion o reemplazo de coleccion vectorial.
- Validaciones de rutas, formatos, contratos JSON, chunks indexables y dimensiones esperadas.
- Limitacion identificada: no se verifico sincronizacion automatica global ni actualizacion incremental garantizada entre `outputs/`, BM25 y Chroma.

**Medidas de seguridad verificadas y limitaciones:**

- Separacion de secretos mediante variables de entorno y plantilla `.env.example`.
- Almacenamiento local de outputs, chunks e indices.
- Niveles de seguridad A-D persistidos en documentos, chunks e indices.
- Filtrado tecnico por nivel maximo de seguridad en retrieval.
- Dependencia externa de OpenAI para extraccion, limpieza y embeddings; Ollama local para generacion cuando esta disponible.
- ngrok descrito como exposicion remota temporal, no como despliegue productivo.
- No se verifico autenticacion de usuarios, roles, permisos por identidad, cifrado de artefactos, auditoria completa ni catalogo documental empresarial.

**Figura creada o pendiente:**

- Creado `docs/tfg/figures/ciclo_vida_datos_rag.mmd`, diagrama Mermaid del ciclo de vida documental desde PDF original hasta respuesta con fuentes.
- En la memoria se dejo marcador de figura para insertar la version renderizada en el documento final.

**Relacion con apartados posteriores:**

- **5.16 Pruebas llevadas a cabo:** 5.15 documenta datos, artefactos y mecanismos de control, pero evita convertir estadisticas de indices o validaciones internas en resultados experimentales finales.
- **5.17 Manual de usuario:** 5.15 identifica artefactos y rutas relevantes que podran traducirse en instrucciones de uso, mantenimiento, regeneracion de indices y gestion de configuracion.

## Revision de coherencia tecnica: 5.11-5.15

**Fecha de revision:** 2026-06-26.

**Apartados revisados:**

- 5.11 Arquitectura.
- 5.12 Tecnologias e integracion de productos de terceros.
- 5.13 Especificacion y analisis de requisitos.
- 5.14 Diseno del software.
- 5.15 Gestion de datos e informacion.

**Evidencias principales utilizadas:**

- `AGENTS.md`, `docs/00_mapa_y_trazabilidad_del_proyecto.md`, auditoria, pendientes, guia de redaccion y registro previo.
- Documentacion tecnica `docs/01_extraccion_y_limpieza.md` a `docs/09_interfaz_web_y_exposicion_remota.md`.
- `src/cli.py`, `src/config.py`, `src/extraccion_limpieza/`, `src/chunking/`, `src/indexing/bm25/`, `src/indexing/embeddings/`, `src/retrieval/hybrid/`, `src/generation/ollama/`, prompts y tests.
- Artefactos reales `outputs/`, `outputs/document_registry.json`, `data/indexes/bm25/`, `data/indexes/chroma/`, `requirements.txt` y `.env.example`.
- Informe creado `docs/tfg/Revision_Coherencia_Tecnica_5_11_a_5_15.md`.

**Contradicciones corregidas:**

- Se matizo en 5.11 que `data/indexes/chroma/` es salida del flujo offline cuando se ejecuta la indexacion vectorial, evitando sugerir que todas las ejecuciones del pipeline la reconstruyen siempre.
- Se corrigio en 5.15 la descripcion de Chroma: `content_for_embedding` se usa para generar vectores, pero Chroma conserva vectores, contenido visible y metadatos asociados.
- Se matizo en 5.15 que la persistencia vectorial evita recalcular embeddings de chunks en cada consulta, aunque la busqueda vectorial online sigue generando el embedding de la pregunta.

**Elementos verificados:**

- Flujo PDF -> raw -> limpio -> metadata -> chunks -> BM25/Chroma -> retrieval hibrido -> RRF -> reranking -> contexto -> Ollama.
- Contratos `document_raw.md`, `document_limpio.md`, `document_metadata.json` y `chunks.json`.
- Campos `content`, `content_for_bm25`, `content_for_embedding`, `chunk_id`, `document_id`, `source_file`, `file_hash_sha256`, `pages`, `section_path`, `security_level`, `security_level_id` y `should_index`.
- Indices BM25 y Chroma observados con 2913 chunks indexados, modelo `text-embedding-3-large`, 3072 dimensiones y coleccion `rag_chunks_openai`.
- UI local con `/api/answer` y ngrok como exposicion temporal parcial.
- Seguridad implementada como metadata A-D y filtrado tecnico, no como autenticacion o autorizacion por usuario.

**Afirmaciones eliminadas o matizadas:**

- Se sustituyo la expresion sobre representaciones semanticas de "alta calidad" por una formulacion verificable: representaciones semanticas configuradas para recuperacion vectorial.
- Se mantuvieron como limitaciones la falta de dataset estable, la ausencia de agentes funcionales, la ausencia de control de acceso empresarial y la falta de despliegue productivo.

**Pendientes:**

- No se anadieron nuevas preguntas a `Pendientes_Memoria_TFG.md`.
- Siguen vigentes los pendientes ya registrados: politica real de niveles A-D, tratamiento de documentos sensibles, modelo Ollama final, estado operativo de ngrok, resultados reales de tests/pruebas manuales y dataset de evaluacion si existiera.

**Riesgo residual de incoherencia:**

- Bajo en los apartados 5.11-5.15 tras las correcciones puntuales.
- Riesgo residual dependiente del entorno: valores finales de `.env`, modelo Ollama usado realmente, instalacion de ngrok, ejecucion real de tests y posibles cambios futuros en artefactos `outputs/` o `data/indexes/`.
## Revision del apartado 5.16: Pruebas llevadas a cabo

- **Fecha de revision:** 2026-06-27.
- **Estado:** revisado y redactado a partir de tests, codigo de diagnostico, configuraciones y artefactos persistidos.
- **Pruebas y evidencias documentadas:** compilacion de `src/` y `tests/`; 53 pruebas `unittest`; procesamiento, limpieza, registro, chunking, BM25, embeddings/Chroma, RRF, filtros, re-ranking, generacion, interfaz y logica de ngrok.
- **Ejecucion verificada en esta revision:** `python -m compileall src tests` finalizo sin errores y `python -m unittest discover -s tests` concluyo con `Ran 53 tests` y `OK`.
- **Artefactos utilizados:** 109 carpetas de `outputs/` con los cuatro contratos documentales; `bm25_stats.json` y `embedding_index_stats.json`, ambos con 2913 chunks indexados y sin omisiones; indice BM25 y coleccion Chroma persistidos.
- **Resultados verificables:** contratos y comportamientos controlados superan la suite; existen artefactos offline e indices para 109 documentos. Los recuentos se interpretan como evidencia operativa, no como metricas de calidad.
- **Evaluacion de retrieval:** hit@k y MRR estan implementados y probados con un caso sintetico; no existe dataset estable ni resultados reales versionados para comparar BM25, embeddings, RRF y re-ranking.
- **Evaluacion de generacion:** contexto, fuentes, prompt, streaming y falta de evidencia estan cubiertos con cliente falso; no se localizaron respuestas reales anotadas ni evaluacion de factualidad, *groundedness*, utilidad o completitud.
- **Interfaz y exposicion:** la API y los recursos web se prueban con componentes simulados; ngrok se prueba mediante mocks, sin evidencia persistida de tunel real o acceso multidispositivo.
- **Limitaciones:** ausencia de prueba end-to-end con servicios reales, ground truth, evaluacion con usuarios, pruebas de carga, seguridad integral, cobertura y CI/CD; `preguntas.txt` esta vacio y no hay logs ni comparativas persistidas.
- **Tablas y anexos pendientes:** tabla futura de consultas etiquetadas y chunks recuperados; anexo futuro de consultas, diagnosticos y respuestas. No se crean por falta de evidencia conservada.
- **Relacion con 5.17, 5.18, 5.19 y 5.20:** los resultados tecnicos verificables sustentan la valoracion posterior; las limitaciones impiden atribuir mejoras cuantitativas, conclusiones de calidad global o cumplimiento productivo sin trabajo experimental adicional.
- **Pendientes:** se mantienen los ya registrados sobre dataset de evaluacion, respuestas reales y criterio corporativo de aceptacion; no se anaden preguntas nuevas.

## Revision del apartado 5.17: Manual de usuario

- **Fecha de revision:** 2026-06-27.
- **Estado:** redactado y contrastado con las CLI, configuraciones, documentacion tecnica, tests y artefactos existentes.
- **Procedimientos documentados:** preparacion del entorno, configuracion de `.env`, procesamiento individual y por lotes, chunking, indexacion BM25 y Chroma, consulta hibrida, generacion con Ollama, interfaz local, exposicion temporal con ngrok y diagnostico basico.
- **Comandos verificados:** se comprobo mediante `--help` la sintaxis de `src.cli`, `src.indexing.bm25.cli`, `src.indexing.embeddings.cli` y `src.retrieval.hybrid.cli` para `pipeline`, indexacion, busqueda, `answer` y `chat-ui`. No se ejecutaron operaciones que llamaran a APIs, descargaran modelos o modificaran indices.
- **Requisitos y dependencias:** Python 3.11 documentado y 3.11.6 observado; entorno Windows/PowerShell conocido; dependencias de `requirements.txt`; OpenAI para extraccion, limpieza, embeddings y consulta vectorial; Ollama para generacion; ngrok opcional para exposicion. No se infieren requisitos de hardware.
- **Configuracion:** se describen `.env.example`, variables principales y valores por defecto verificables sin revelar `.env` ni credenciales. Se advierte que la configuracion de modelo, dimensiones y coleccion debe coincidir con Chroma.
- **Funcionalidades parciales:** ngrok esta integrado y probado con mocks, pero no instalado en el entorno inspeccionado; no hay dataset de evaluacion distribuido, actualizacion incremental global, instalador propio ni URL de clonacion documentada.
- **Incidencias y limitaciones:** se incorporo una tabla para credencial OpenAI, rutas PDF, extraccion, chunking, BM25, Chroma, reranker, Ollama, interfaz, puerto y ngrok. Se mantienen como limites la dependencia externa, ausencia de autenticacion, caracter local/demostrativo y falta de prueba end-to-end real.
- **Relacion con 5.16:** el manual diferencia sintaxis comprobada, tests reproducibles y operaciones no ejecutadas; utiliza los 53 tests superados como verificacion tecnica, no como garantia de calidad RAG.
- **Relacion con 5.18 y anexos:** los procedimientos y limitaciones sirven de base para valorar resultados y trabajo futuro; siguen propuestos anexos de consultas, evidencias y respuestas cuando existan ejecuciones conservadas.
- **Pendientes:** no se anaden preguntas nuevas; siguen vigentes las relativas a modelo Ollama definitivo, estado operativo de ngrok, politica de seguridad y evidencia de evaluacion real.

## Revision del apartado 5.18: Principales aportaciones

- **Fecha de revision:** 2026-06-27.
- **Estado:** redactado y contrastado con los objetivos de 5.8, el alcance de 5.9, el codigo, los artefactos, las pruebas y la documentacion tecnica.
- **Aportaciones documentadas:** pipeline PDF auditable; representacion intermedia y procedencia; chunking orientado a retrieval; doble indexacion persistente; recuperacion hibrida con RRF y re-ranking; contexto evidencial; separacion offline/online; interfaces operativas; validacion modular y documentacion trazable.
- **Objetivos relacionados:** se vincularon las aportaciones con los objetivos especificos 2 a 13. El objetivo 1 actua como motivacion del problema y no se presenta como implementacion tecnica independiente.
- **Evidencias utilizadas:** modulos de `src/`; contratos `document_raw.md`, `document_limpio.md`, `document_metadata.json` y `chunks.json`; 109 conjuntos documentales; indices BM25 y Chroma con 2913 chunks; suite de 53 tests; diagnostics y CLI; interfaz y documentos `docs/01_...md` a `docs/09_...md`.
- **Limites y matices:** no se atribuye novedad cientifica a tecnicas o bibliotecas estandar ni se afirma mejora cuantitativa. Se distinguen integracion funcional, utilidad razonada y resultados no evaluados.
- **Elementos parciales:** trazabilidad por pagina, niveles A-D, evaluacion hit@k/MRR, re-ranking, ngrok y reproducibilidad completa. Estan implementados como campos, infraestructura o integraciones, pero carecen de validacion suficiente para conclusiones mas amplias.
- **Fuera de alcance:** formatos no PDF, agentes, permisos por usuario, despliegue productivo, actualizacion incremental garantizada, evaluacion de respuestas y pruebas con usuarios finales.
- **Relacion con 5.19:** 5.18 identifica el valor respaldado del trabajo sin adelantar una conclusion global sobre exito o calidad.
- **Relacion con 5.20:** se mencionan limites solo para acotar las aportaciones; no se desarrolla aqui la hoja de ruta futura.
- **Pendientes:** no se anaden preguntas nuevas a `Pendientes_Memoria_TFG.md`.

## Revision del apartado 5.19: Conclusiones

- **Fecha de revision:** 2026-06-27.
- **Estado:** redactado y contrastado con problema, objetivos, alcance, aportaciones, codigo, pruebas y artefactos.
- **Objetivos evaluados:** se analizaron los trece objetivos especificos de 5.8. Los objetivos nucleares de pipeline, indexacion y retrieval estan alcanzados en implementacion; metadatos, chunking, RRF, re-ranking, generacion, interfaz y evaluacion se matizan cuando requieren validacion adicional o tienen alcance parcial.
- **Conclusion global:** el problema se resuelve funcionalmente dentro del prototipo PDF y del corpus local, pero no existe evidencia suficiente para afirmar calidad global, superioridad de configuraciones, seguridad empresarial o aptitud productiva.
- **Conclusiones tecnicas:** utilidad de separar offline/online; dependencia encadenada de preparacion, chunking y retrieval; necesidad de metadatos; complementariedad razonada de BM25 y embeddings; RRF y BGE implementados sin beneficio cuantificado; generacion restringida por evidencia; modularidad; diferencia entre tests funcionales y evaluacion RAG.
- **Evidencias principales:** 109 conjuntos documentales, BM25 y Chroma con 2913 chunks, modulos de todas las fases, 53 tests superados, diagnosticos hit@k/MRR e interfaz local.
- **Limitaciones reflejadas:** calidad variable de PDFs, trazabilidad por pagina parcial, soporte solo PDF, reconstruccion manual, dependencias OpenAI/Ollama/BGE, ngrok demostrativo, ausencia de control de acceso real, dataset estable, respuestas evaluadas, usuarios finales y pruebas de rendimiento.
- **Marcador personal:** se incluyo una reflexion tecnica prudente y un marcador para completar la experiencia personal con informacion del autor.
- **Pendientes anadidos:** cinco preguntas sobre aprendizajes, dificultades, decisiones, valoracion del resultado y competencias adquiridas o reforzadas.
- **Relacion con 5.20:** las limitaciones se usan para interpretar las conclusiones; las propuestas concretas de mejora y priorizacion quedan reservadas para trabajo futuro.

## Revision del apartado 5.20: Vias de trabajo futuro

- **Fecha de revision:** 2026-06-27.
- **Estado:** redactado a partir de limitaciones verificadas, componentes parciales, pruebas, artefactos y conclusiones de 5.19.
- **Lineas futuras documentadas:** calidad de extraccion y encoding; OCR/layout y formatos adicionales; manifiesto de artefactos; sincronizacion e indexacion incremental; chunking adaptativo y parent-child; calibracion de embeddings, RRF y BGE; dataset y evaluacion de respuestas; observabilidad; usuarios; seguridad; despliegue e integraciones empresariales.
- **Limitaciones de origen:** soporte solo PDF, calidad documental variable, paginas y encoding incompletos, indices sin invalidacion global, parametros no calibrados, ausencia de ground truth, respuestas no evaluadas, logs no persistentes, ngrok temporal y falta de identidad o autorizacion.
- **Prioridades propuestas:** corto plazo para dataset, manifiesto, validacion documental, test end-to-end y diagnosticos; medio plazo para calibracion, evaluacion de respuestas, indexacion incremental, chunking avanzado, documentos complejos y usuarios; largo plazo para control de acceso, formatos, despliegue e integraciones.
- **Elementos condicionados por validacion:** OCR especializado, chunking adaptativo, parent-child retrieval, modelos de embeddings, parametros hibridos, re-ranking, alternativas locales y seleccion de contexto se formulan como hipotesis que requieren comparacion experimental.
- **Seguridad y despliegue:** se condicionan a una politica de datos, identidades, roles, auditoria e infraestructura objetivo; ngrok se mantiene como mecanismo demostrativo.
- **Relacion con anexos y referencias:** un futuro dataset, matriz de configuraciones, reportes por consulta, rubricas de respuesta y pruebas de usuarios deberian conservarse como anexos experimentales. No se introduce bibliografia nueva en este apartado.
- **Cierre de la memoria:** 5.20 completa la secuencia desde limitaciones y conclusiones hacia una evolucion incremental, sin presentar propuestas como resultados implementados.
- **Pendientes:** no se anaden preguntas nuevas; `Pendientes_Memoria_TFG.md` ya recoge la prioridad futura real, integracion Flexygo, API estable y alternativas a OpenAI que requieren confirmacion del autor.

## Revision del apartado 5.21: Referencias

- **Fecha de revision:** 2026-06-27.
- **Estado:** inventario creado y bibliografia redactada con fuentes academicas y oficiales verificadas.
- **Estilo bibliografico:** IEEE numerado, al no existir un estilo consolidado previo en la memoria.
- **Numero de referencias:** 18 entradas verificadas.
- **Fuentes academicas incluidas:** Transformer de Vaswani et al.; RAG de Lewis et al.; BM25 de Robertson y Zaragoza; DPR de Karpukhin et al.; RRF de Cormack, Clarke y Buettcher; re-ranking con BERT de Nogueira y Cho.
- **Fuentes oficiales incluidas:** OpenAI Responses, vision y `text-embedding-3-large`; Chroma; ficha BAAI del reranker; FlagEmbedding; Ollama; PyMuPDF; `rank_bm25`; Python `http.server`; ngrok; Python `unittest`.
- **Inventario:** creado `docs/tfg/Inventario_Referencias_TFG.md` con relacion entre conceptos, apartados, fuentes, tipo y estado.
- **Citas pendientes:** el inventario registra puntos recomendados en 5.7-5.20. No se insertaron citas en esos apartados porque la tarea limita la edicion de la memoria a 5.21.
- **Referencias excluidas:** documentos corporativos sensibles, blogs, foros, dependencias auxiliares sin valor bibliografico central, agentes no implementados, formatos no PDF y soluciones de seguridad o despliegue inexistentes.
- **Pendientes:** la politica corporativa A-D requeriria una fuente autorizada o confirmacion del autor; ya figura como cuestion pendiente de seguridad y no se duplica.
- **Relacion con anexos y cierre:** las futuras tablas experimentales o capturas deberan citar sus fuentes y configuraciones; no se incorporan como referencias bibliograficas mientras no existan como resultados verificables.

## Revision del apartado 5.22: Anexos

- **Fecha de revision:** 2026-06-27.
- **Estado:** se ha creado una plantilla breve y orientativa; no se han incorporado anexos definitivos.
- **Categorias sugeridas:** estructura resumida del repositorio; comandos principales; ejemplos documentales y chunks; casos de prueba y resultados de recuperacion; diagramas adicionales; capturas de la interfaz web; y configuracion de ejemplo sin credenciales.
- **Alcance:** todas las categorias se mantienen expresamente como pendientes y requieren seleccion, verificacion y completado manual por parte del autor.
- **Proteccion de la informacion:** antes de incorporar cualquier material deberan eliminarse o anonimizarse credenciales, datos empresariales, rutas privadas, identificadores, contenido documental no autorizado y resultados que no cuenten con evidencia verificable.

## Revisión de coherencia y fidelidad: 5.16–5.22

- **Fecha de revision:** 2026-06-27.
- **Apartados revisados:** 5.16 Pruebas, 5.17 Manual de usuario, 5.18 Aportaciones, 5.19 Conclusiones, 5.20 Vias de trabajo futuro, 5.21 Referencias y 5.22 Anexos.
- **Evidencias principales:** codigo y CLI de todas las fases; 53 tests ejecutados con resultado `OK`; 109 conjuntos documentales; indices BM25 y Chroma con 2913 chunks; configuraciones, prompts, documentacion tecnica e inventario bibliografico.
- **Contradicciones corregidas:** la interfaz se describe ahora como visualizadora de resultados recuperados, sin equipararlos automaticamente con el subconjunto exacto de fuentes usado por el generador; la conclusion global se matiza como problema abordado funcionalmente dentro del prototipo.
- **Afirmaciones matizadas:** se distingue con mayor precision entre implementacion consultable y calidad demostrada; el entorno conocido deja de denominarse requisito minimo; las fuentes bibliograficas se separan expresamente de la evidencia experimental propia.
- **Redundancias y redaccion:** se conservaron los recuentos donde cumplen una funcion probatoria o conclusiva y se comprobo la codificacion UTF-8 real del bloque para descartar falsos positivos de mojibake producidos por la visualizacion de PowerShell.
- **Cuestiones personales pendientes:** se mantiene sin completar la reflexion personal de 5.19; no se anaden preguntas porque las necesarias ya figuran en `Pendientes_Memoria_TFG.md`.
- **Referencias revisadas:** se conservaron las 18 entradas IEEE y se insertaron citas puntuales en 5.16-5.20 para RAG, BM25, recuperacion densa, RRF, re-ranking, OpenAI, Chroma, BGE, Ollama, `http.server`, ngrok y `unittest`.
- **Anexos sugeridos:** 5.22 permanece como plantilla opcional con siete categorias pendientes; no se incorporan anexos ficticios ni materiales sensibles.
- **Riesgo residual:** bajo para coherencia tecnica; permanece condicionado por la falta de dataset estable, pruebas end-to-end con servicios reales, evaluacion de respuestas, validacion con usuarios, reflexion personal y seleccion definitiva de anexos.
