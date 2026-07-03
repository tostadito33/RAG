# Auditoría de la memoria del TFG

## 1. Criterio de auditoría

Esta auditoría compara `docs/tfg/Memoria_TFG.md` con el estado real del repositorio. Se considera verificado aquello que tiene evidencia en código, tests, configuración o artefactos generados. Las afirmaciones sin respaldo directo se clasifican como incompletas, incorrectas o pendientes de confirmación.

La memoria actual llega hasta el apartado 5.10. Los apartados 5.11 a 5.22 aparecen en la guía, pero todavía no están redactados en `Memoria_TFG.md`.

## 2. Auditoría por apartados existentes

### 5.1. Portada

- Verificado: existe un identificador `TFG_ID: PQQOBQX` y se indica que es un TFG tipo I.
- Incompleto: faltan título oficial validado, autor, tutor o tutores, titulación, centro, universidad, curso académico y fecha de defensa.
- Incorrecto o a matizar: no se detectan errores técnicos, pero el título contiene mojibake en el archivo inspeccionado.
- Evidencia: `docs/tfg/Memoria_TFG.md`, `docs/tfg/Guia_Redaccion_Memoria_TFG.md`.
- Material útil: portada oficial con plantilla de la universidad.
- Estado: requiere información adicional del autor.

### 5.2. Dedicatoria

- Verificado: apartado opcional.
- Incompleto: no contiene texto definitivo.
- Incorrecto o a matizar: sin incidencias técnicas.
- Evidencia: guía de redacción.
- Material útil: texto del autor o decisión explícita de omitirlo.
- Estado: requiere decisión del autor.

### 5.3. Agradecimientos

- Verificado: apartado opcional.
- Incompleto: no contiene texto definitivo.
- Incorrecto o a matizar: sin incidencias técnicas.
- Evidencia: guía de redacción.
- Material útil: nombres o entidades que el autor quiera mencionar.
- Estado: requiere decisión del autor.

### 5.4. Índice de contenidos

- Verificado: se declara pendiente de generación automática.
- Incompleto: debe generarse cuando la memoria esté cerrada.
- Incorrecto o a matizar: sin incidencias técnicas.
- Evidencia: guía de redacción.
- Material útil: documento final con estilos/títulos definitivos.
- Estado: no puede cerrarse todavía.

### 5.5. Índice de ilustraciones

- Verificado: se declara pendiente.
- Incompleto: faltan figuras definitivas.
- Incorrecto o a matizar: sin incidencias técnicas.
- Evidencia: guía de redacción y marcadores de figura en la memoria.
- Material útil: diagramas de arquitectura, flujo offline, flujo online, RRF, UI y evidencia de artefactos.
- Estado: requiere figuras definitivas.

### 5.6. Índice de tablas

- Verificado: se declara pendiente.
- Incompleto: faltan tablas definitivas.
- Incorrecto o a matizar: sin incidencias técnicas.
- Evidencia: guía de redacción y tablas ya iniciadas en 5.10.
- Material útil: tabla de requisitos, tecnologías, contratos de datos, pruebas y planificación.
- Estado: requiere cierre de contenido.

### 5.7. Introducción

- Verificado: la motivación general sobre RAG, alucinaciones, necesidad de trazabilidad y documentación corporativa es coherente con el proyecto.
- Verificado: el proyecto real procesa PDFs corporativos y construye un RAG híbrido con BM25, embeddings, RRF, reranking y generación con Ollama.
- Incompleto: faltan citas bibliográficas reales para RAG, transformers, BM25, embeddings, Chroma, RRF, reranking y Ollama/OpenAI si se mencionan.
- A matizar: se mencionan tickets de soporte y bases de datos corporativas como parte del contexto empresarial. En el repositorio no hay agentes de tickets ni consultas a base de datos implementadas.
- A matizar: se habla de permisos de usuario como requisito crítico. El código conserva niveles de seguridad y filtra por `max_security_level`, pero no implementa usuarios, login, sesiones ni roles.
- Evidencia: `README.md`, `PROJECT_HANDOFF.md`, `src/retrieval/hybrid/filters.py`, `src/generation/ollama/`, ausencia de `src/agents/`.
- Material útil: figura conceptual separando claramente "implementado en este TFG" de "ecosistema externo o futuro".
- Estado: puede redactarse, pero requiere matizar alcance y añadir referencias.

### 5.8. Objetivos

- Verificado: objetivos 2, 4, 5, 6 y 7 están respaldados por código: extracción/limpieza, chunking, BM25, embeddings, RRF y reranking.
- Verificado parcialmente: objetivo 10 está respaldado por `diagnostics.py` y tests para hit@k/MRR, pero no se observó dataset estable de evaluación.
- Incompleto: objetivo 3 usa la expresión "extracción jerárquica"; en el código la jerarquía se reconstruye principalmente en chunking a partir de Markdown limpio y encabezados, no como un módulo independiente llamado Hierarchy Extraction.
- A matizar: objetivo 8 debe formularse como "metadatos y filtros por nivel de seguridad", no como control de acceso completo por permisos de usuario.
- A matizar: objetivo 9 debe presentarse como integración conceptual o contexto empresarial, no como implementación dentro del repositorio.
- Evidencia: `src/chunking/chunker.py`, `src/indexing/bm25/`, `src/indexing/embeddings/`, `src/retrieval/hybrid/rrf.py`, `src/retrieval/hybrid/reranker.py`, `src/retrieval/hybrid/diagnostics.py`.
- Material útil: tabla de objetivos con columna "grado de implementación".
- Estado: puede completarse con matices.

### 5.8. Alcance

- Verificado: el alcance principal del agente RAG documental coincide con el código.
- Verificado: quedan fuera entrenamiento desde cero y construcción de una base vectorial desde bajo nivel.
- Incompleto: debe indicar explícitamente que la ingesta funcional implementada es PDF.
- A matizar: "funcional, seguro y extensible" debe explicarse con precisión. Es funcional como pipeline local; la seguridad implementada es metadata/filtro, no seguridad corporativa integral.
- A matizar: la convivencia con otros agentes es conceptual; no hay implementación de enrutador multiagente, tickets ni SQL.
- Evidencia: `src/cli.py`, `src/extraccion_limpieza/`, `src/retrieval/hybrid/`, `AGENTS.md`.
- Material útil: diagrama de límites de alcance.
- Estado: puede redactarse ya si se ajustan los límites.

### 5.9. Resumen de la solución propuesta

- Verificado: existen dos flujos: preparación offline e interacción online.
- Verificado: la representación intermedia real es Markdown (`document_raw.md`, `document_limpio.md`).
- Verificado: se generan chunks con metadatos de documento, sección, seguridad y campos específicos para BM25/embeddings.
- Verificado: existen BM25, embeddings OpenAI, Chroma, RRF, reranking BGE y contexto para Ollama.
- Incompleto: "documentos corporativos en distintos formatos" debe corregirse o matizarse; el código implementa PDFs.
- Incompleto: "Hierarchy Extraction" debe explicarse como parsing jerárquico del Markdown en `chunker.py`, no como subsistema separado.
- A matizar: "recuperación léxica y vectorial en paralelo" es correcto conceptualmente, pero el código las ejecuta de forma secuencial dentro de `HybridRetriever.search()`, no con concurrencia explícita.
- Incorrecto o no verificado: la consulta no incorpora una cuenta con sesión iniciada. La CLI permite `--max-security-level` y filtros; la UI recibe `max_security_level` desde configuración de arranque, no desde autenticación.
- Evidencia: `src/retrieval/hybrid/retriever.py`, `src/retrieval/hybrid/filters.py`, `src/generation/ollama/context.py`.
- Material útil: tres figuras: flujo offline, flujo online y contrato de resultado recuperado.
- Estado: puede redactarse ya con correcciones de alcance.

### 5.10. Planificación y seguimiento

- Verificado: la metodología iterativa es coherente con la evolución técnica descrita y con la estructura modular final.
- Verificado: las fases de extracción, chunking, indexación, retrieval, reranking, contexto y documentación tienen respaldo en código.
- Incompleto: faltan fechas reales, duración de fases, hitos verificables, desviaciones temporales y evidencias de seguimiento.
- A matizar: la fase "control de acceso documental" debe describirse como filtrado por metadatos de seguridad, sin usuarios ni permisos reales.
- A matizar: la integración con ecosistema empresarial debe figurar como encaje conceptual o externo.
- Evidencia: `PROJECT_HANDOFF.md`, módulos `src/`, tests, timestamps en artefactos `document_metadata.json`, `bm25_stats.json`, `embedding_index_stats.json`.
- Material útil: línea temporal con fechas aportadas por el autor, tabla previsto/real/desviaciones, anexos con comandos usados.
- Estado: requiere información adicional del autor para fechas y planificación real; la parte técnica puede redactarse.

## 3. Apartados de la guía todavía no redactados

| Apartado | Estado técnico para redactar | Evidencia disponible | Información pendiente |
|---|---|---|---|
| 5.11 Arquitectura | Redactable ya. | `README.md`, `PROJECT_HANDOFF.md`, `src/`. | Decidir nivel de detalle y figuras definitivas. |
| 5.12 Tecnologías e integración de terceros | Redactable ya. | `requirements.txt`, `.env.example`, clientes OpenAI/Ollama/Chroma/ngrok. | Referencias bibliográficas y versiones exactas si se requieren. |
| 5.13 Requisitos | Parcialmente redactable. | Funcionalidades implementadas y limitaciones. | Requisitos empresariales reales, requisitos no funcionales priorizados. |
| 5.14 Diseño software | Redactable ya. | Contratos, módulos y flujos. | Diagramas UML/actividad si se desean. |
| 5.15 Gestión de datos e información | Redactable ya. | `outputs/`, `chunks.json`, índices, registry. | Política real de datos sensibles y retención. |
| 5.16 Pruebas | Redactable parcialmente. | Tests unitarios y comandos de validación. | Resultados reales de ejecución completa y pruebas manuales. |
| 5.17 Manual de usuario | Redactable parcialmente. | README y CLI. | Entorno final recomendado, capturas, instrucciones Ollama/ngrok validadas. |
| 5.18 Principales aportaciones | Redactable con cautela. | Pipeline completo y trazabilidad. | Priorización del autor. |
| 5.19 Conclusiones | Requiere cierre. | Limitaciones y estado real. | Valoración personal/técnica del autor. |
| 5.20 Trabajo futuro | Redactable ya. | Limitaciones detectadas. | Prioridades reales del proyecto o empresa. |
| 5.21 Referencias | Requiere autor. | Tecnologías identificadas. | Fuentes realmente consultadas y estilo bibliográfico. |
| 5.22 Anexos | Redactable parcialmente. | Comandos, contratos JSON, capturas posibles. | Figuras, salidas de tests, anexos administrativos. |

## 4. Riesgos principales de precisión en la memoria

- Presentar control de acceso por usuario como implementado. La evidencia solo soporta filtros por metadata y `max_security_level`.
- Presentar agentes de tickets, base de datos o enrutador multiagente como implementados. No se han localizado.
- Presentar ingesta multiformato como implementada. El flujo real trabaja con PDFs.
- Presentar evaluación cuantitativa cerrada como realizada. Existen métricas y CLI, pero falta dataset estable observado y resultados experimentales.
- Presentar ngrok como despliegue productivo. Es exposición temporal de una UI local.
- Presentar limpieza determinista completa como camino principal. El flujo principal usa OpenAI para canonicalización; `cleaner.py` contiene utilidades relevantes, pero no sustituye el paso principal de `processor.py`.
- Omitir el problema de mojibake visible en artefactos y documentos.

## 5. Evidencias recomendadas para anexos

- Fragmento de `document_metadata.json` con hash, seguridad, extracción, limpieza y chunking.
- Fragmento de `chunks.json` mostrando `content`, `content_for_bm25`, `content_for_embedding` y `section_path`.
- Estadísticas de `bm25_stats.json` y `embedding_index_stats.json`.
- Diagrama de flujo offline.
- Diagrama de flujo online.
- Tabla de comandos CLI principales.
- Tabla de tests por módulo.
- Captura de la UI web local, si el autor la valida manualmente.

