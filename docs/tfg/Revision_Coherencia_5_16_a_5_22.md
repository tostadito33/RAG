# Revision de coherencia y fidelidad de los apartados 5.16 a 5.22

**Fecha de revision:** 2026-06-27.

## 1. Resumen de los apartados revisados

- **5.16. Pruebas llevadas a cabo:** aporta la evidencia de validacion y separa tests reproducibles, artefactos observados y evaluacion de calidad pendiente.
- **5.17. Manual de usuario:** traslada la implementacion a procedimientos de instalacion, preparacion, indexacion, consulta y demostracion remota.
- **5.18. Principales aportaciones:** identifica el valor de integracion, adaptacion y trazabilidad del trabajo sin atribuir novedad cientifica a tecnicas preexistentes.
- **5.19. Conclusiones:** sintetiza el grado de cumplimiento, las conclusiones tecnicas y las limitaciones, dejando la reflexion personal pendiente del autor.
- **5.20. Vias de trabajo futuro:** deriva evoluciones concretas de limitaciones verificadas y componentes parciales.
- **5.21. Referencias:** proporciona respaldo academico y oficial a algoritmos, modelos, bibliotecas y servicios relevantes.
- **5.22. Anexos:** mantiene una plantilla opcional para material complementario que aun no forma parte de la memoria definitiva.

## 2. Matriz de coherencia

| Elemento o afirmacion | 5.16 Pruebas | 5.17 Manual | 5.18 Aportaciones | 5.19 Conclusiones | 5.20 Futuro | 5.21 Referencias | 5.22 Anexos | Estado de coherencia | Evidencia del repositorio | Accion propuesta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pipeline PDF y contratos documentales | Tests y 109 conjuntos observados | Procedimientos `process-*` y `chunk-*` | Integracion documental trazable | Alcanzado con limites de fidelidad | Validacion y multiformato futuros | PyMuPDF y OpenAI | Ejemplos solo sugeridos | Coherente | `src/extraccion_limpieza/`, `src/chunking/`, `outputs/` | Conservar |
| Suite automatizada | 53 tests y compilacion ejecutados | Comandos reproducibles | Validacion modular | Evidencia funcional, no calidad global | E2E futuro | `unittest` | Casos solo sugeridos | Coherente | Ejecucion actual: 53 tests, `OK` | Incorporar cita [18] |
| BM25 y Chroma | Contratos y 2913 chunks en cada indice | Construccion y consulta separadas | Doble indexacion | Objetivos alcanzados en implementacion | Sincronizacion y evaluacion futuras | BM25, OpenAI y Chroma | Resultados solo sugeridos | Coherente | `data/indexes/bm25/`, `data/indexes/chroma/` | Conservar y citar fuentes tecnicas donde proceda |
| Retrieval hibrido y RRF | Tests sinteticos; sin benchmark real | `search`, `compare` y `eval` | Integracion funcional | Complementariedad razonada, no mejora demostrada | Calibracion futura | [3]-[5] | Evaluacion solo sugerida | Coherente | `retriever.py`, `rrf.py`, `diagnostics.py` | Incorporar citas [3]-[5] |
| Re-ranking BGE | Modelo falso en tests | Activable y desactivable | Integrado con impacto no cuantificado | Pendiente de validacion real | Comparacion futura | [6], [11], [12] | Sin anexo real | Coherente | `reranker.py`, tests y configuracion | Incorporar citas [6], [11], [12] |
| Generacion con Ollama | Cliente falso; sin respuestas reales evaluadas | Requiere servicio y modelo local | Contexto evidencial | Implementada, calidad pendiente | Rubrica futura | [13] | Respuestas solo sugeridas | Coherente | `src/generation/ollama/`, tests | Conservar y citar [13] |
| Interfaz web | API probada con dobles | Procedimiento local | Interfaz funcional | Sin validacion de usuarios | E2E y usabilidad futuros | [16] | Capturas solo sugeridas | Importante: precision mejorable | `chat_ui.py`, `app.js`, tests | Sustituir "fragmentos utilizados" por "resultados recuperados" |
| ngrok | Logica probada con mocks | Demostracion temporal | Extension parcial | No productivo | Despliegue seguro futuro | [17] | Capturas solo sugeridas | Coherente | `ngrok.py`, `chat_ui_ngrok.py`, tests; binario no localizado | Conservar y citar [17] |
| Seguridad A-D | Tests de filtros | Advertencia de que no autoriza usuarios | Trazabilidad parcial | Sin autenticacion ni roles | Control de acceso futuro | Sin referencia a solucion inexistente | Revision sensible pendiente | Coherente | `security.py`, `filters.py`, tests | Conservar |
| Aportaciones | Evidencia modular | Operabilidad | Integracion, no innovacion cientifica | Valor acotado al prototipo | Evolucion condicionada | Fundamentos [1]-[6] | Sin anexos incorporados | Coherente | Codigo, artefactos y tests | Conservar; anadir citas de sintesis |
| Referencias bibliograficas | Sin citas inline actuales | Sin citas inline actuales | Sin citas inline actuales | Sin citas inline actuales | Sin citas inline actuales | 18 entradas uniformes | No aplica | Importante: conexion academica incompleta | `Inventario_Referencias_TFG.md` | Insertar citas puntuales en 5.16-5.20 |
| Plantilla de anexos | Propone futuras evidencias | Propone comandos | No altera aportaciones | No altera conclusiones | Compatible con lineas futuras | No incorpora fuentes nuevas | Todos pendientes | Coherente | `docs/`, `tests/`, `outputs/`, `docs/tfg/figures/` | Conservar como plantilla opcional |

## 3. Contradicciones detectadas

### Criticas

No se han detectado contradicciones criticas. Ninguno de los apartados presenta autenticacion, agentes, evaluacion con usuarios, despliegue productivo o metricas reales de retrieval como capacidades demostradas.

### Importantes

1. **Apartado afectado: 5.17.6.** La expresion "fragmentos utilizados" puede interpretarse como evidencia de que la interfaz muestra solo los chunks finalmente incorporados al contexto. El frontend renderiza `data.retrieved`, mientras que las fuentes del contexto se devuelven separadamente en `sources`. Debe hablarse de resultados o fragmentos recuperados y evitar equipararlos automaticamente con las fuentes usadas por el generador.
2. **Apartados afectados: 5.16-5.21.** La bibliografia es pertinente y uniforme, pero no existen citas numeradas en el cuerpo de 5.16-5.20. El inventario ya identifica los puntos recomendados. Deben incorporarse citas puntuales para relacionar fundamentos y documentacion oficial con las afirmaciones, sin usar esas fuentes como prueba de resultados propios.

### Menores

1. **Apartado afectado: 5.17.2.** El titulo "requisitos minimos" puede sugerir una especificacion de hardware o compatibilidad que el repositorio no aporta. Conviene denominarlo "requisitos previos y entorno verificado".
2. **Apartado afectado: 5.19.1.** "El problema se ha resuelto" es mas concluyente que la evidencia disponible, aunque el parrafo lo matiza despues. Debe reformularse como problema abordado funcionalmente dentro del prototipo.
3. **Apartados afectados: 5.16, 5.18 y 5.19.** Los recuentos de 53 tests, 109 conjuntos y 2913 chunks se repiten. Son pertinentes en pruebas y conclusiones, pero en aportaciones pueden mantenerse solo cuando actuan como evidencia de la tabla.

## 4. Afirmaciones insuficientemente respaldadas

- La calidad global de la extraccion, los chunks, la recuperacion y las respuestas carece de dataset anotado y debe seguir formulandose como pendiente de evaluacion.
- La mejora aportada por RRF o BGE frente a BM25 o embeddings aislados no esta demostrada sobre el corpus real.
- El acceso remoto real mediante ngrok y desde otros dispositivos no cuenta con una ejecucion conservada; solo esta verificada la logica con mocks.
- La experiencia con usuarios finales, la usabilidad y la aceptacion empresarial no estan evaluadas.
- La reflexion personal del autor no puede derivarse del repositorio y debe permanecer como marcador pendiente.
- Los requisitos de hardware, la compatibilidad multiplataforma y el rendimiento no estan establecidos.
- La bibliografia verifica fundamentos y tecnologias, pero no acredita resultados experimentales del proyecto.

## 5. Repeticiones o solapamientos

- **Pruebas y conclusiones:** 5.16 debe conservar el detalle metodologico; 5.19 solo necesita la implicacion de esa evidencia sobre el grado de cumplimiento.
- **Aportaciones y conclusiones:** 5.18 explica el valor construido; 5.19 debe juzgar el alcance alcanzado. Se mantienen ambos, evitando convertir el resumen de aportaciones en una segunda lista de resultados.
- **Limitaciones y futuro:** 5.19 identifica limites; 5.20 los transforma en acciones. La estructura actual respeta esta division, aunque repite necesariamente el origen de cada propuesta.
- **Manual y arquitectura:** 5.17 usa nombres de componentes solo para operar el sistema y no debe volver a desarrollar el diseno interno.
- **Referencias y tecnologias:** 5.21 debe seguir como lista bibliografica; las citas inline conectaran las fuentes sin repetir descripciones tecnologicas.
- **Anexos y contenido principal:** 5.22 no debe duplicar comandos, pruebas ni diagramas hasta que el autor seleccione material definitivo.

## 6. Coherencia de referencias y anexos

Las 18 referencias de 5.21 corresponden a fundamentos o componentes presentes: Transformer, RAG, BM25, recuperacion densa, RRF, re-ranking, OpenAI, Chroma, BGE/FlagEmbedding, Ollama, PyMuPDF, `rank_bm25`, `http.server`, ngrok y `unittest`. No se observan duplicados ni referencias a agentes, formatos no PDF o controles de acceso inexistentes. El estilo IEEE es uniforme en numeracion, autores, titulos, datos editoriales y acceso web. La principal carencia es la ausencia de llamadas numeradas desde el cuerpo, que debe corregirse en los apartados editables.

El apartado 5.22 no promete anexos existentes: todos se marcan como pendientes. Sus categorias son compatibles con materiales potenciales del repositorio, pero los ejemplos documentales, resultados, capturas y configuraciones deben revisarse y anonimizarse antes de incorporarse.

## 7. Preguntas pendientes

No se anaden preguntas nuevas. `Pendientes_Memoria_TFG.md` ya recoge la reflexion personal, las pruebas manuales no conservadas, el modelo Ollama final, el estado operativo de ngrok, las fuentes realmente consultadas y la seleccion de anexos. Esas cuestiones no pueden resolverse con el repositorio y siguen requiriendo confirmacion del autor.

## 8. Correcciones propuestas por apartado

- **5.16:** incorporar referencias a `unittest`, RRF y re-ranking sin alterar los resultados.
- **5.17:** precisar el entorno verificado, distinguir resultados recuperados de fuentes usadas e incorporar referencias oficiales relevantes.
- **5.18:** citar los fundamentos de las tecnicas integradas.
- **5.19:** matizar "problema resuelto", conservar el marcador personal y citar RAG, BM25, recuperacion densa, RRF, re-ranking y Ollama.
- **5.20:** citar ngrok solo como tecnologia de tunel; conservar todas las propuestas como futuras.
- **5.21:** conservar las 18 entradas y aclarar que su uso en el texto fundamenta conceptos, no resultados propios.
- **5.22:** conservar la plantilla breve, opcional y completamente pendiente.

## 9. Elementos correctamente respaldados que no deben modificarse

- Ejecucion actual de `compileall` y 53 tests con resultado `OK`.
- Existencia de 109 carpetas documentales con los cuatro contratos y de 2913 chunks en BM25 y Chroma.
- Uso de fakes y mocks para servicios externos y ausencia de prueba end-to-end completa.
- Falta de dataset estable, resultados reales de retrieval y respuestas evaluadas.
- Clasificacion de ngrok como demostracion temporal y no despliegue productivo.
- Ausencia de autenticacion, roles, agentes funcionales y seguridad empresarial avanzada.
- Aportacion entendida como integracion y adaptacion, no como invencion de BM25, RRF, BGE u otras tecnicas.
- Reflexion personal y anexos definitivos mantenidos como pendientes del autor.
