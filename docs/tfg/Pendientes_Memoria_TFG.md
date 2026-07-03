# Pendientes para completar la memoria del TFG

Este documento recoge únicamente información que no puede determinarse con fiabilidad revisando el repositorio.

## 1. Datos administrativos

- Nombre completo del autor.
- Tutor o tutores académicos.
- Titulación, centro, universidad y curso académico.
- Fecha prevista o real de defensa.
- Título definitivo aprobado por la universidad.
- Formato oficial de portada y requisitos de entrega.

## 2. Decisiones personales y académicas

- Si se incluirá dedicatoria.
- Si se incluirán agradecimientos.
- Idioma final de la memoria y tratamiento de textos con mojibake.
- Estilo bibliográfico exigido o preferido: APA, IEEE, ISO 690 u otro.
- Fuentes bibliográficas realmente consultadas por el autor.

## 3. Contexto empresarial

- Descripción autorizada de la empresa o entorno AHORA/Flexygo que pueda aparecer en la memoria.
- Qué documentos o familias documentales pueden mencionarse explícitamente y cuáles deben anonimizarse.
- Alcance real esperado de la integración empresarial.
- Qué partes del ecosistema de agentes de tickets o base de datos existen fuera de este repositorio.
- Si el autor quiere presentar esos agentes como contexto externo, trabajo paralelo o trabajo futuro.

## 4. Planificación y seguimiento

- Fechas reales de inicio, hitos, iteraciones y cierre.
- Planificación prevista inicial, si existió.
- Desviaciones temporales reales por fase.
- Evidencias de seguimiento: commits externos, notas, tareas, reuniones, capturas o registros.
- Dedicación aproximada por fase.

## 5. Validación y resultados

- Resultados reales de `python -m compileall src tests`.
- Resultados reales de `python -m unittest discover -s tests`.
- Pruebas manuales realizadas con preguntas concretas.
- Preguntas representativas que se usaron o se quieran usar para evaluación.
- Ground truth o chunks esperados para un dataset de evaluación.
- Métricas finales que el autor quiera reportar, si se calculan.
- Capturas de respuestas generadas con Ollama que puedan incorporarse.

## 6. Entorno de ejecución

- Versión exacta de Python utilizada durante el desarrollo.
- Sistema operativo y hardware principal.
- Disponibilidad real de GPU/CUDA para el reranker.
- Modelo Ollama usado finalmente en pruebas: por ejemplo `llama3.1:8b` u otro.
- Estado real de instalación y autenticación de ngrok.
- Costes aproximados o límites de uso de OpenAI, si se quieren mencionar.

## 7. Figuras, tablas y anexos

- Capturas definitivas de la interfaz web.
- Diagramas que el autor quiera incluir con formato final.
- Tabla de planificación prevista frente a real.
- Tabla de requisitos funcionales y no funcionales validada por el autor.
- Anexo con comandos de instalación y uso.
- Anexo con ejemplos de documentos o fragmentos, si pueden mostrarse sin exponer información sensible.

## 8. Seguridad y privacidad

- Política real deseada para niveles A, B, C y D.
- Si esos niveles corresponden a una política interna formal o solo a una aproximación técnica.
- Reglas reales de permisos por usuario o rol, si existen fuera del repositorio.
- Decisión sobre cómo describir documentos sensibles y contratos en la memoria.
- Si se deben anonimizar nombres de archivos, empresa, productos o rutas.

## 9. Trabajo futuro priorizado

- Prioridad real entre autenticación, permisos por usuario, dataset de evaluación, soporte multiformato, reparación de mojibake, despliegue productivo y agentes externos.
- Si se prevé integrar el sistema en Flexygo a corto plazo.
- Si se desea crear una API estable además de la CLI y la UI local.
- Si se mantendrá OpenAI para extracción/embeddings o se evaluarán alternativas locales.

## 10. Reflexión personal para las conclusiones

- Cuáles han sido los aprendizajes personales más relevantes durante el desarrollo del TFG.
- Qué fases o problemas resultaron más difíciles y cómo se abordaron.
- Qué decisiones técnicas cambiaron la forma de plantear o desarrollar el proyecto.
- Cómo valora el autor el resultado alcanzado respecto a sus expectativas iniciales.
- Qué competencias técnicas, metodológicas o profesionales considera que ha adquirido o reforzado.
