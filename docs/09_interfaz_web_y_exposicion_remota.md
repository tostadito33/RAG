# 09. Interfaz web y exposicion remota

## 1. Introduccion

La interfaz web constituye la capa de interaccion directa entre el usuario y el sistema RAG corporativo. El pipeline interno del proyecto se encarga de procesar documentos, generar chunks, construir indices, recuperar evidencia y producir respuestas con un modelo local de Ollama. La interfaz web no sustituye estas fases: actua como una capa de presentacion y transporte que permite formular consultas desde un navegador y visualizar de forma mas accesible la respuesta generada, las fuentes recuperadas y parte de la trazabilidad asociada.

La diferencia principal entre el pipeline interno y esta capa es funcional. El pipeline opera sobre artefactos tecnicos, como `chunks.json`, indices BM25, colecciones Chroma y objetos de recuperacion. La interfaz web, en cambio, expone una experiencia de uso basada en HTML, CSS y JavaScript que envia preguntas al backend mediante HTTP y presenta el resultado sin exigir al usuario ejecutar comandos interactivos en consola.

La implementacion verificada se encuentra en el paquete `src/retrieval/hybrid/`. El servidor web se implementa con la libreria estandar de Python `http.server`, concretamente mediante `ThreadingHTTPServer` y `BaseHTTPRequestHandler`, y no mediante un framework externo como Flask, FastAPI o Django. Los recursos del frontend se almacenan en `src/retrieval/hybrid/chat_ui_assets/` y son servidos por el propio servidor Python.

La interfaz se relaciona con el nucleo RAG a traves de dos objetos ya existentes en el proyecto: `HybridRetriever`, responsable de la recuperacion hibrida, y `OllamaRAGGenerator`, responsable de construir una respuesta final a partir de los chunks recuperados. Por tanto, la web es una capa de entrada y salida: recibe una pregunta, invoca el pipeline RAG y devuelve al navegador una respuesta estructurada en JSON.

Ademas, el proyecto incluye una integracion con ngrok para exponer temporalmente la interfaz local mediante una URL publica HTTPS. Esta exposicion remota esta implementada como un mecanismo operativo para demostraciones o pruebas desde otros dispositivos, no como un despliegue productivo permanente. El codigo arranca un tunel `ngrok http` hacia el servidor local, consulta la API local de ngrok y muestra la URL publica obtenida.

Debe distinguirse entre tres escenarios:

| Escenario | Caracterizacion |
| --- | --- |
| Ejecucion local | El navegador accede a `http://127.0.0.1:7860` en el mismo equipo. |
| Demostracion remota con ngrok | Un dispositivo externo accede a una URL publica temporal que redirige hacia el servidor local. |
| Despliegue productivo | No esta implementado en el repositorio. Requeriria autenticacion, control de acceso, observabilidad, infraestructura estable y politicas de seguridad adicionales. |

## 2. Objetivos funcionales de la fase

Los objetivos funcionales verificados de la interfaz web son los siguientes.

| Objetivo | Implementacion verificada | Problema que resuelve |
| --- | --- | --- |
| Proporcionar una interfaz de consulta | `index.html` define un formulario con `textarea` y boton de envio. | Evita que el usuario tenga que interactuar exclusivamente con la CLI. |
| Enviar preguntas al backend | `app.js` realiza `fetch("/api/answer", { method: "POST", ... })`. | Conecta la entrada del navegador con el servidor Python. |
| Mostrar respuestas del RAG | `app.js` agrega un mensaje de asistente con `data.answer`. | Permite leer la respuesta en una vista de chat. |
| Mostrar fuentes recuperadas | `renderSources(data)` usa `data.retrieved`. | Expone trazabilidad de chunks, documentos, paginas y puntuaciones. |
| Mostrar estados de procesamiento | El elemento `#status` cambia durante la consulta. | Informa al usuario de que el sistema esta recuperando evidencia y generando respuesta. |
| Mostrar errores | El bloque `catch` de `app.js` agrega un mensaje de tipo error. | Evita fallos silenciosos ante errores de red o backend. |
| Iniciar un servidor local | `run_chat_ui()` crea un `ThreadingHTTPServer`. | Permite servir frontend y endpoint API desde Python. |
| Exponer temporalmente el servicio mediante ngrok | `run_chat_ui_with_ngrok()` invoca `start_ngrok_tunnel()`. | Permite acceder desde otros dispositivos sin configurar un servidor publico permanente. |
| Desacoplar frontend y logica RAG | Assets en `chat_ui_assets/`; backend en `chat_ui.py`; tunel en `ngrok.py`. | Facilita evolucionar la interfaz sin modificar retrieval o generacion. |

No se ha verificado persistencia de conversaciones, autenticacion de usuarios, gestion de sesiones, subida de documentos desde la interfaz ni administracion de indices desde el navegador.

## 3. Ubicacion dentro de la arquitectura global

Flujo local verificado:

```text
Usuario desde navegador
    |
    v
Frontend web: HTML, CSS y JavaScript
    |
    v
Peticion HTTP POST /api/answer
    |
    v
Servidor de interfaz: ThreadingHTTPServer
    |
    v
ChatUIApp.answer()
    |
    v
Retrieval hibrido: HybridRetriever.search()
    |
    v
Generacion de respuesta: OllamaRAGGenerator.answer()
    |
    v
Respuesta JSON estructurada
    |
    v
Renderizado en la interfaz
```

Flujo con ngrok verificado:

```text
Dispositivo externo
    |
    v
URL publica HTTPS de ngrok
    |
    v
Tunel ngrok hacia el equipo local
    |
    v
Servidor web local en 127.0.0.1:7860
    |
    v
Pipeline RAG: retrieval hibrido y generacion
```

Los datos que circulan entre navegador y backend son peticiones y respuestas JSON. El navegador envia una pregunta textual bajo el campo `question`. El backend devuelve la pregunta normalizada, la respuesta del modelo, el nombre del modelo, fuentes generadas, chunks recuperados, numero de chunks omitidos y diagnosticos de recuperacion.

Componentes por responsabilidad:

- Frontend: `index.html`, `app.js` y `styles.css`.
- Backend de interfaz: `chat_ui.py`.
- Exposicion remota: `chat_ui_ngrok.py` y `ngrok.py`.
- Nucleo RAG: `HybridRetriever` en `retriever.py` y `OllamaRAGGenerator` en `src/generation/ollama/generator.py`.
- Configuracion operativa: argumentos de `src/retrieval/hybrid/cli.py`, `.env` y `.env.example`.

Las dependencias criticas que deben mantenerse compatibles son los indices BM25, la coleccion Chroma, el modelo de reranking si esta activado, la configuracion de Ollama y la estructura esperada de los resultados de retrieval.

## 4. Organizacion del codigo y responsabilidades

| Componente | Ruta | Tipo | Responsabilidad | Entradas | Salidas | Dependencias |
| --- | --- | --- | --- | --- | --- | --- |
| Servidor de interfaz | `src/retrieval/hybrid/chat_ui.py` | Backend Python | Crear servidor HTTP, servir HTML/assets, recibir consultas y devolver JSON. | `HybridRetriever`, `OllamaRAGGenerator`, host, puerto, filtros. | HTTP HTML, CSS, JS, JSON. | `http.server`, `json`, `logging`, retrieval, generacion. |
| Aplicacion de chat | `ChatUIApp` en `chat_ui.py` | Adaptador backend | Coordinar retrieval y generacion para una pregunta. | `question`, filtros, nivel maximo de seguridad. | Diccionario serializable a JSON. | `HybridRetriever.search()`, `OllamaRAGGenerator.answer()`. |
| Recursos estaticos | `src/retrieval/hybrid/chat_ui_assets/` | Frontend | Alojar HTML, CSS y JS. | Solicitudes GET a `/`, `/assets/...`. | Pagina y recursos de la interfaz. | Servidor de `chat_ui.py`. |
| HTML | `chat_ui_assets/index.html` | Frontend | Definir estructura: cabecera, estado, area de mensajes, formulario y panel de fuentes. | Carga inicial del navegador. | DOM base. | `styles.css`, `app.js`. |
| JavaScript | `chat_ui_assets/app.js` | Frontend | Gestionar tema, envio de preguntas, renderizado de mensajes, fuentes y errores. | Eventos de formulario y boton de tema. | Peticiones HTTP y actualizaciones DOM. | API `fetch`, `localStorage`, endpoint `/api/answer`. |
| CSS | `chat_ui_assets/styles.css` | Frontend | Estilos visuales, responsive design y tema claro/oscuro. | Variables CSS y atributos `data-theme`. | Presentacion visual. | Navegador compatible con CSS moderno. |
| Tunel ngrok | `src/retrieval/hybrid/ngrok.py` | Backend operativo | Lanzar proceso ngrok, esperar URL publica y cerrar proceso. | Puerto, host, binario, region, dominio, API local. | `NgrokTunnel` con URL publica. | Binario `ngrok`, API local `127.0.0.1:4040`. |
| Orquestador ngrok | `src/retrieval/hybrid/chat_ui_ngrok.py` | Backend operativo | Arrancar servidor, tunel y cierre coordinado. | Retriever, generator, parametros ngrok. | Servidor activo y URL publica impresa. | `chat_ui.py`, `ngrok.py`. |
| CLI | `src/retrieval/hybrid/cli.py` | Entrada operativa | Exponer `chat-ui` y opciones de retrieval, Ollama y ngrok. | Argumentos de consola. | Ejecucion local o con tunel. | `argparse`, retrieval, generacion, ngrok. |
| Retrieval hibrido | `src/retrieval/hybrid/retriever.py` | Nucleo RAG | Recuperar chunks mediante BM25, embeddings, RRF y reranking opcional. | Consulta, filtros, parametros top-k. | Lista de resultados. | Indice BM25, Chroma, reranker. |
| Generador Ollama | `src/generation/ollama/generator.py` | Nucleo RAG | Construir respuesta final basada en contexto. | Pregunta y chunks recuperados. | `RAGAnswer`. | Cliente Ollama y contexto de evidencia. |
| Tests de interfaz | `tests/test_chat_ui.py` | Pruebas | Verificar payload, assets, tema y URL local. | Dobles de retriever/generator. | Assertions unitarias. | `unittest`. |
| Tests ngrok | `tests/test_ngrok_tunnel.py` | Pruebas | Verificar comando ngrok y extraccion de URL publica. | Payloads simulados y mocks. | Assertions unitarias. | `unittest.mock`. |

No existe una intervencion funcional de `src/agents/` en esta capa. En el estado inspeccionado, el flujo web se apoya en `src/retrieval/hybrid/` y `src/generation/ollama/`.

## 5. Arquitectura frontend

### Estructura HTML

El archivo `src/retrieval/hybrid/chat_ui_assets/index.html` define una pagina HTML estatica en idioma espanol (`lang="es"`) con tema inicial claro (`data-theme="light"`). La estructura principal incluye:

- `header`, con el titulo `RAG Chat`, un estado inicial y un boton de cambio de tema.
- `section#messages`, destinada a contener los mensajes de usuario, asistente y error.
- `form#form`, con `textarea#question` y boton `#send`.
- `aside`, con el titulo `Fuentes recuperadas` y el contenedor `#sources`.
- Carga de CSS desde `/assets/styles.css`.
- Carga de JavaScript desde `/assets/app.js`.

### Comportamiento JavaScript

El archivo `app.js` implementa la logica de interaccion en el navegador:

- Obtiene referencias a `form`, `textarea`, boton de envio, area de mensajes, panel de fuentes, estado y boton de tema.
- Lee la preferencia `rag-chat-theme` desde `localStorage`.
- Si no hay preferencia guardada, usa `window.matchMedia("(prefers-color-scheme: dark)")` para decidir tema inicial.
- Define `setTheme(theme)` para actualizar `document.documentElement.dataset.theme`, guardar la preferencia y ajustar `aria-pressed`.
- Define `addMessage(kind, label, text)` para agregar mensajes al area principal.
- Define `renderSources(data)` para representar los chunks recuperados.
- Envia preguntas mediante `fetch("/api/answer")`.
- Gestiona errores con `try/catch`.
- Permite enviar con Enter si no se pulsa Shift.

No se ha verificado historial persistente de conversacion. Los mensajes se conservan en el DOM mientras la pagina permanece abierta, pero no se guardan en almacenamiento persistente. La unica persistencia frontend verificada es la preferencia de tema en `localStorage`.

### Estilos CSS

El archivo `styles.css` define:

- Variables CSS para tema claro y oscuro.
- Layout principal con una columna de chat y un panel lateral de fuentes.
- Burbujas para mensajes de usuario, asistente y error.
- Tarjetas de fuentes recuperadas.
- Chips de metadatos.
- Boton animado de cambio de tema.
- Media queries para adaptar la interfaz a pantallas de ancho inferior a 920 px y 560 px.

### Flujo de interaccion de usuario

1. El usuario introduce una pregunta en `textarea#question`.
2. Al enviar el formulario, `app.js` intercepta el evento `submit` con `event.preventDefault()`.
3. El texto se normaliza con `trim()`. Si queda vacio, no se envia ninguna peticion.
4. Se agrega un mensaje de usuario al DOM mediante `addMessage("user", "Tu", question)`.
5. Se limpia el cuadro de texto, se deshabilita el boton de envio y se actualiza el estado a `Recuperando evidencia y generando respuesta...`.
6. El navegador realiza una peticion `POST` a `/api/answer` con JSON.
7. Si la respuesta HTTP no es correcta o el JSON contiene `error`, se lanza una excepcion.
8. Si la respuesta es correcta, se agrega el mensaje del asistente con `data.answer`.
9. Se llama a `renderSources(data)` para mostrar los resultados de `data.retrieved`.
10. Se actualiza el estado con el numero de fuentes recuperadas.
11. En caso de error, se agrega un mensaje visual de tipo error y el estado pasa a `No se pudo completar la pregunta.`
12. En todos los casos, el boton se vuelve a habilitar y el foco regresa al textarea.

## 6. Arquitectura backend de la interfaz

La interfaz backend utiliza exclusivamente la libreria estandar de Python para el servidor HTTP. En `chat_ui.py`, la funcion `build_chat_ui_server()` construye un `ThreadingHTTPServer` con el host y puerto recibidos. La clase manejadora se define dinamicamente mediante `_handler_factory(app)`, que captura una instancia de `ChatUIApp`.

No existe un framework web externo. La serializacion y deserializacion JSON se realiza con el modulo estandar `json`. Los recursos estaticos se sirven leyendo archivos del directorio `chat_ui_assets/`.

La ejecucion local se produce mediante `run_chat_ui()`, que:

1. Construye el servidor con `build_chat_ui_server()`.
2. Llama a `serve_chat_ui_server()`.
3. Imprime la URL local.
4. Abre opcionalmente el navegador si `open_browser=True`.
5. Ejecuta `server.serve_forever()`.
6. Cierra el servidor en el bloque `finally`.

### Endpoints y rutas existentes

| Endpoint o ruta | Metodo | Entrada | Procesamiento | Salida | Errores posibles |
| --- | --- | --- | --- | --- | --- |
| `/` | GET | Ninguna | Devuelve `INDEX_HTML`. | HTML con `Content-Type: text/html; charset=utf-8`. | No se gestionan errores especificos de lectura en tiempo de peticion, porque `INDEX_HTML` se carga al importar el modulo. |
| `/index.html` | GET | Ninguna | Devuelve `INDEX_HTML`. | HTML. | Igual que `/`. |
| `/health` | GET | Ninguna | Devuelve `{"ok": true}`. | JSON. | No se observan errores especificos. |
| `/assets/styles.css` | GET | Ninguna | `_asset_response()` lee `styles.css`. | CSS con `Content-Type: text/css; charset=utf-8`. | Si el archivo no existe, la excepcion no se captura explicitamente en `do_GET`. |
| `/assets/app.js` | GET | Ninguna | `_asset_response()` lee `app.js`. | JavaScript con `Content-Type: application/javascript; charset=utf-8`. | Si el archivo no existe, la excepcion no se captura explicitamente en `do_GET`. |
| Cualquier otra ruta GET | GET | Ninguna | No coincide con rutas conocidas. | `{"error": "Ruta no encontrada."}` con 404. | Ruta inexistente. |
| `/api/answer` | POST | JSON con campo `question`. | Lee JSON, extrae pregunta, invoca `ChatUIApp.answer()`. | JSON con respuesta, fuentes, chunks y diagnosticos. | Excepcion capturada y devuelta como `{"error": "..."}` con 500. |
| Cualquier otra ruta POST | POST | Cualquier cuerpo. | No coincide con `/api/answer`. | `{"error": "Ruta no encontrada."}` con 404. | Ruta inexistente. |

El backend registra mensajes mediante `logging`. `log_message()` redirige el log de peticiones HTTP a `logger.info`. Los errores durante `POST /api/answer` se registran con `logger.exception("Fallo atendiendo pregunta desde chat-ui")`.

## 7. Comunicacion entre frontend y backend

La comunicacion es HTTP convencional mediante `fetch`. No existe streaming, polling, WebSocket ni Server-Sent Events en la interfaz web. La respuesta se procesa cuando el backend ha terminado retrieval y generacion.

### Peticion real

`app.js` envia:

```javascript
fetch("/api/answer", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ question }),
});
```

Ejemplo JSON anonimo:

```json
{
  "question": "Consulta de ejemplo"
}
```

El campo real es `question`, no `query`. Si el usuario envia una cadena vacia desde el frontend, no se realiza la peticion. Si el backend recibe una pregunta vacia, `ChatUIApp.answer()` lanza `ValueError("La pregunta no puede estar vacia.")`, que el handler transforma en respuesta HTTP 500 con campo `error`.

### Respuesta real

`ChatUIApp.answer()` devuelve un diccionario con esta estructura:

```json
{
  "question": "Consulta de ejemplo",
  "answer": "Respuesta generada por el sistema",
  "model": "llama3.1:8b",
  "sources": [
    {
      "label": "S1",
      "chunk_id": "chunk_anonimo",
      "document_id": "documento_anonimo",
      "source_file": "documento.pdf",
      "pages": [1],
      "section_path": ["Seccion"],
      "rank": 1,
      "score": 0.9
    }
  ],
  "omitted_chunks": 0,
  "retrieved": [
    {
      "chunk_id": "chunk_anonimo",
      "document_id": "documento_anonimo",
      "source_file": "documento.pdf",
      "rank": 1,
      "score": 0.9,
      "retriever": "hybrid_rrf_reranked",
      "pages": [1],
      "section_path": ["Seccion"],
      "content": "Fragmento recuperado",
      "fusion": {
        "bm25_rank": 2,
        "embedding_rank": 1,
        "rrf_score": 0.03,
        "reranker_score": 0.9
      }
    }
  ],
  "diagnostics": {
    "bm25_count": 1,
    "embedding_count": 1,
    "hybrid_count": 1,
    "reranked_count": 1,
    "warnings": [],
    "timings": {
      "total_ms": 1.2
    }
  }
}
```

El frontend utiliza `data.answer`, `data.model` y `data.retrieved`. La lista `sources` tambien se devuelve, pero el renderizado actual de fuentes usa `retrieved`, no `sources`.

### Estructura de error

Errores del backend en `/api/answer`:

```json
{
  "error": "Descripcion del error"
}
```

Errores por ruta inexistente:

```json
{
  "error": "Ruta no encontrada."
}
```

No se implementan reintentos automaticos ni timeout propio en `app.js`. El comportamiento depende del timeout del navegador y del tiempo que tarde el backend en completar retrieval y generacion.

## 8. Integracion con retrieval y generacion

La integracion se concentra en `ChatUIApp.answer()`:

```text
question.strip()
    |
    v
HybridRetriever.search(question, filters=..., max_security_level=...)
    |
    v
OllamaRAGGenerator.answer(question, results)
    |
    v
payload JSON para el navegador
```

El objeto `HybridRetriever` se instancia desde la CLI con `_retriever(args)`. Sus parametros proceden de argumentos como `--bm25-index`, `--chroma-persist-dir`, `--chroma-collection`, `--bm25-top-k`, `--embedding-top-k`, `--final-top-k`, `--rerank-top-k` o `--allow-partial`.

La consulta se envia al retriever como texto plano. El retriever aplica:

- filtros construidos con `build_filters()`;
- filtro de seguridad opcional mediante `max_security_level`;
- busqueda BM25;
- busqueda vectorial con Chroma;
- fusion RRF;
- reranking mediante Jina API si esta activado.

El generador `OllamaRAGGenerator` recibe los chunks recuperados. En `build_evidence_context()`, cada resultado se transforma en fuente numerada `[S1]`, `[S2]`, etc., con `chunk_id`, documento, paginas y seccion. Si no hay suficientes fuentes, se devuelve una respuesta de ausencia de contexto suficiente. Si hay evidencia, el generador llama al cliente de Ollama y construye un `RAGAnswer`.

La interfaz no repite internamente la logica de BM25, embeddings o generacion. Reutiliza los servicios existentes del proyecto y conserva trazabilidad al devolver tanto las fuentes de generacion (`sources`) como los resultados recuperados (`retrieved`).

Si retrieval o generacion fallan, la excepcion se captura en `do_POST()` y se devuelve al navegador como JSON de error con estado HTTP 500. El frontend muestra ese error como mensaje visual.

## 9. Inicio local y ejecucion operativa

### Requisitos previos verificados

- Python con dependencias instaladas desde `requirements.txt`.
- Indice BM25 disponible en `data/indexes/bm25`, salvo que se proporcione otra ruta con `--bm25-index`.
- Persistencia Chroma disponible en `data/indexes/chroma`, salvo que se proporcione otra ruta con `--chroma-persist-dir`.
- Coleccion Chroma `rag_chunks_openai`, salvo que se indique otra con `--chroma-collection`.
- Ollama accesible en `OLLAMA_BASE_URL` o mediante `--ollama-base-url`.
- Modelo de Ollama configurado mediante `OLLAMA_MODEL` o `--ollama-model`.
- Si el reranker esta activado, `JINA_API_KEY`, conectividad y cuota disponible en Jina API.

### Comando local principal

```bash
python -m src.retrieval.hybrid.cli chat-ui --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

### Comando local con host, puerto y apertura de navegador

```bash
python -m src.retrieval.hybrid.cli chat-ui --host 127.0.0.1 --port 7860 --open-browser
```

El comando anterior usa los valores por defecto de indices y coleccion si no se pasan explicitamente. Para una ejecucion completamente explicita:

```bash
python -m src.retrieval.hybrid.cli chat-ui --host 127.0.0.1 --port 7860 --open-browser --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

### Acceso desde navegador

Con los valores por defecto:

```text
http://127.0.0.1:7860
```

El servidor imprime:

```text
Interfaz chat RAG disponible en http://127.0.0.1:7860
Pulsa Ctrl+C para detener el servidor.
```

### Errores frecuentes

| Error | Causa probable | Comportamiento verificado |
| --- | --- | --- |
| `FileNotFoundError` al iniciar | Falta indice BM25 o directorio Chroma. | `HybridRetriever` valida rutas al construirse. |
| Fallo de generacion | Ollama no disponible, modelo no descargado o error de cliente. | El endpoint devuelve `{"error": "..."}` con HTTP 500. |
| Pregunta vacia enviada al backend | JSON sin `question` o con texto vacio. | `ChatUIApp.answer()` lanza `ValueError`; el endpoint devuelve error 500. |
| Ruta inexistente | URL no definida. | Respuesta JSON 404 con `Ruta no encontrada.` |
| Puerto ocupado | `ThreadingHTTPServer` no puede enlazar host/puerto. | Excepcion durante arranque del servidor. |

## 10. Exposicion remota mediante ngrok

La exposicion remota mediante ngrok esta implementada. Su objetivo es permitir que un dispositivo externo acceda temporalmente a la interfaz local sin desplegar el proyecto en un servidor publico.

Flujo implementado:

```text
Navegador externo
    |
    v
URL publica temporal
    |
    v
Tunel ngrok
    |
    v
Servidor local del RAG
    |
    v
Retrieval y generacion
```

El comando principal es:

```bash
python -m src.retrieval.hybrid.cli chat-ui --ngrok --host 127.0.0.1 --port 7860 --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai
```

La ruta de ejecucion real es:

1. `src/retrieval/hybrid/cli.py` detecta `args.ngrok`.
2. Se construyen `HybridRetriever` y `OllamaRAGGenerator`.
3. Se llama a `run_chat_ui_with_ngrok()`.
4. `build_chat_ui_server()` crea el servidor local.
5. `start_ngrok_tunnel()` resuelve el ejecutable de ngrok.
6. Se ejecuta un proceso equivalente a:

```bash
ngrok http http://127.0.0.1:7860
```

7. `wait_for_public_url()` consulta:

```text
http://127.0.0.1:4040/api/tunnels
```

8. `public_url_from_tunnels()` selecciona una URL `https://`.
9. La consola imprime la URL local y la URL publica.
10. Al pulsar Ctrl+C, se cierra el servidor y se termina el proceso ngrok.

Opciones implementadas:

```bash
python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-bin "C:\ruta\ngrok.exe"
python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-region eu
python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-domain tu-dominio.ngrok.app
python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-startup-timeout 45
```

### Autenticacion de ngrok

`.env.example` contiene `NGROK_AUTHTOKEN=`, pero el codigo actual de `ngrok.py` no lee esta variable. La implementacion usa el binario `ngrok` y la configuracion propia de ngrok instalada en el sistema. Por tanto, si ngrok ya esta autenticado en el equipo, el comando puede funcionar sin introducir el token durante la ejecucion del proyecto.

Aspecto pendiente de confirmar en cada equipo: que el binario `ngrok` este instalado, disponible en `PATH` o indicado mediante `--ngrok-bin`, y que este autenticado segun los requisitos de la instalacion local de ngrok.

### Diferencia entre tunel de desarrollo y despliegue productivo

ngrok es adecuado para demostraciones, pruebas y validacion desde otros dispositivos porque reduce la friccion operativa: no exige abrir puertos manualmente ni desplegar infraestructura publica. Sin embargo, en este proyecto se utiliza como tunel temporal hacia un equipo local.

Limitaciones y riesgos generales de este enfoque:

- La disponibilidad depende de que el equipo local permanezca encendido.
- La disponibilidad depende de que el proceso Python y el proceso ngrok sigan activos.
- La URL publica puede ser temporal si no se usa un dominio reservado.
- La conectividad depende del servicio externo de tunneling.
- El proyecto no implementa autenticacion propia antes de permitir consultas.
- No existe control de usuarios, sesiones ni auditoria por identidad.
- No se ha verificado configuracion de rate limiting ni proteccion ante abuso.

Estas limitaciones no significan que el tunel sea inservible; significan que no debe presentarse como despliegue productivo corporativo sin controles adicionales.

## 11. Configuracion, dependencias y variables de entorno

| Elemento | Ubicacion | Proposito | Obligatorio | Riesgo si falta |
| --- | --- | --- | --- | --- |
| `python-dotenv` | `requirements.txt` | Cargar variables desde `.env`. | Si se usan variables de entorno del proyecto, si. | Defaults o argumentos CLI pueden no coincidir con el entorno esperado. |
| `rank-bm25` | `requirements.txt` | Soportar indice BM25. | Para retrieval hibrido. | Fallo al recuperar por via lexica. |
| `chromadb` | `requirements.txt` | Acceso a indice vectorial. | Para retrieval hibrido. | Fallo al recuperar embeddings. |
| Jina Reranker API | `JINA_API_KEY` y configuracion de retrieval | Reranking remoto. | Si `RERANK_ENABLED=true`. | Fallo de red, autenticacion, cuota o disponibilidad. |
| `OLLAMA_MODEL` | `.env.example`, `load_ollama_generation_config()` | Modelo usado por generacion. | Recomendado. | Se usa fallback `qwen2.5:1.5b` si no se pasa argumento ni env. |
| `OLLAMA_BASE_URL` | `.env.example`, `load_ollama_generation_config()` | URL de Ollama. | Si Ollama no esta en `http://localhost:11434`. | Fallo de conexion a Ollama. |
| `OLLAMA_TIMEOUT_SECONDS` | `.env.example` | Timeout del cliente Ollama. | No, tiene default. | Generaciones largas pueden fallar antes o esperar demasiado. |
| `RAG_MAX_CONTEXT_CHARS` | `.env.example` | Limite de contexto textual enviado al generador. | No, tiene default. | Contexto excesivo o insuficiente segun configuracion. |
| `RAG_MAX_CHUNK_CHARS` | `.env.example` | Limite por chunk en contexto. | No, tiene default. | Chunks largos pueden truncarse. |
| `HYBRID_BM25_TOP_K` | `.env.example`, `config.py` | Numero de resultados BM25. | No, tiene default. | Cambia el conjunto candidato. |
| `HYBRID_EMBEDDING_TOP_K` | `.env.example`, `config.py` | Numero de resultados vectoriales. | No, tiene default. | Cambia el conjunto candidato. |
| `RERANK_TOP_K` | `.env.example`, `config.py` | Numero final tras reranking. | No, tiene default en codigo. | Cambia cuantos chunks llegan a generacion. |
| `NGROK_AUTHTOKEN` | `.env.example` | Marcador documental de token ngrok. | No lo lee el codigo actual. | Puede inducir confusion si se espera autenticacion desde `.env`. |
| `--host` | CLI `chat-ui` | Host de enlace del servidor. | No, default `127.0.0.1`. | Un host inadecuado puede impedir acceso local o tunel. |
| `--port` | CLI `chat-ui` | Puerto del servidor. | No, default `7860`. | Puerto ocupado impide iniciar. |
| `--ngrok-bin` | CLI `chat-ui` | Ruta/nombre del ejecutable ngrok. | Solo si `ngrok` no esta en `PATH`. | No se encuentra el binario. |
| `--ngrok-api-url` | CLI `chat-ui` | API local para leer tuneles. | No, default `http://127.0.0.1:4040`. | No se puede obtener URL publica. |

No existen dependencias frontend instaladas mediante npm. El frontend usa HTML, CSS y JavaScript nativo.

No se ha verificado configuracion CORS. El frontend y el backend se sirven desde el mismo origen cuando se accede localmente o mediante ngrok, por lo que el flujo actual no requiere CORS explicito.

## 12. Trazabilidad, visualizacion de fuentes y experiencia de usuario

La interfaz presenta trazabilidad principalmente a traves del panel `Fuentes recuperadas`, que se rellena con `data.retrieved`.

Para cada resultado recuperado se muestra:

- `rank`;
- `source_file`;
- `chunk_id`;
- paginas (`pages`);
- ruta de seccion (`section_path`);
- fragmento de contenido (`content`);
- puntuacion (`score`);
- nombre del recuperador (`retriever`);
- ranking BM25 (`fusion.bm25_rank`);
- ranking embedding (`fusion.embedding_rank`).

El backend tambien devuelve `sources`, derivadas del contexto usado por el generador. Estas fuentes incluyen `label`, `chunk_id`, `document_id`, `source_file`, `pages`, `section_path`, `rank` y `score`. La UI actual, sin embargo, renderiza el panel lateral desde `retrieved`. Esto permite inspeccionar los chunks recuperados aunque la respuesta textual use citas `[S1]`, `[S2]` generadas por el modulo de Ollama.

Esta informacion contribuye a la confianza del usuario porque permite contrastar la respuesta con documentos y fragmentos concretos. Tambien facilita la depuracion tecnica: si una respuesta parece incorrecta, el usuario o desarrollador puede revisar que chunks fueron recuperados, con que puntuacion y desde que fuente.

Limitaciones verificables:

- No hay enlaces clicables a paginas del PDF.
- No hay visor de documento integrado.
- No hay resaltado semantico de la parte exacta utilizada por el modelo.
- No hay persistencia de historial.
- No se muestra explicitamente `omitted_chunks` en la interfaz, aunque se devuelve en JSON.
- La UI renderiza `retrieved`, no necesariamente solo las fuentes finalmente usadas por el generador.

## 13. Seguridad, privacidad y riesgos de exposicion remota

### Mecanismos implementados

| Mecanismo | Estado verificado | Evidencia |
| --- | --- | --- |
| Validacion de pregunta vacia en frontend | Implementada parcialmente. | `app.js` no envia si `!question`. |
| Validacion de pregunta vacia en backend | Implementada. | `ChatUIApp.answer()` lanza `ValueError`. |
| Filtros por documento/fuente/version | Implementados desde CLI. | `_filters(args)` usa `build_filters()`. |
| Filtro por nivel maximo de seguridad | Implementado como parametro opcional. | `max_security_level` pasa a `HybridRetriever.search()`. |
| Gestion de secretos mediante `.env` | Implementada para configuracion general. | `load_dotenv()` en configuracion de retrieval y Ollama. |
| HTTPS en acceso remoto | Proporcionado por la URL publica HTTPS de ngrok cuando se obtiene. | `public_url_from_tunnels()` selecciona URLs que empiezan por `https://`. |
| Logs de errores backend | Implementados. | `logger.exception()` en `do_POST()`. |

### Mecanismos no verificados o no implementados

No se observa en el codigo:

- autenticacion de usuarios;
- autorizacion por rol;
- sesiones;
- cookies de sesion;
- restricciones por IP;
- rate limiting;
- CSRF tokens;
- CORS explicito;
- proteccion especifica frente a prompt injection en la capa web;
- auditoria por usuario;
- cifrado propio de la aplicacion;
- redaccion automatica de contenido sensible;
- control de concurrencia por usuario;
- persistencia segura de conversaciones.

### Riesgos y limitaciones de seguridad

Exponer un RAG corporativo mediante un tunel remoto introduce riesgos que deben evaluarse antes de cualquier uso real con informacion sensible:

- Si no existe autenticacion, cualquier persona con la URL publica podria enviar preguntas mientras el tunel este activo.
- Las respuestas pueden incluir fragmentos o metadatos de documentos recuperados.
- El panel de fuentes expone `source_file`, `chunk_id`, paginas, secciones y contenido recuperado.
- Un usuario externo podria consumir recursos locales de retrieval, reranking y Ollama.
- Entradas maliciosas podrian intentar manipular el comportamiento del modelo, aunque el prompt del generador exige usar solo el contexto.
- La URL publica depende de un proveedor externo de tuneles.
- No hay trazabilidad de identidad de usuarios si varias personas acceden al mismo enlace.
- Un error de configuracion del equipo local o de ngrok podria ampliar la exposicion mas alla de lo previsto.

Estos riesgos no implican que se haya producido una exposicion indebida; son consecuencias tecnicas razonables de publicar una interfaz sin autenticacion propia.

## 14. Decisiones tecnicas y justificacion

| Decision implementada | Evidencia en codigo | Problema que resuelve | Justificacion tecnica | Ventajas | Limitaciones o riesgos | Impacto sobre el RAG |
| --- | --- | --- | --- | --- | --- | --- |
| Usar HTML/CSS/JavaScript nativo | `chat_ui_assets/index.html`, `app.js`, `styles.css` | Crear UI sin toolchain frontend. | Reduce dependencias y complejidad de despliegue. | Facil de servir desde Python. | Menor estructura que frameworks SPA. | No altera retrieval ni generacion. |
| Servidor con `ThreadingHTTPServer` | `build_chat_ui_server()` | Servir pagina y API local. | Suficiente para una interfaz simple de desarrollo. | Sin dependencia web externa. | No incorpora utilidades avanzadas de seguridad o middleware. | Actua como adaptador hacia el RAG. |
| Endpoint unico de respuesta | `POST /api/answer` en `do_POST()` | Centralizar consulta del chat. | Simplifica contrato frontend-backend. | Facil de probar. | No hay endpoints separados para historial o feedback. | Invoca retrieval y generacion secuencialmente. |
| Servir assets desde lista cerrada | `_asset_response()` | Evitar servidor de archivos generico. | Solo expone `styles.css` y `app.js`. | Superficie reducida. | Si se agregan assets hay que actualizar el mapa. | Sin impacto directo. |
| Reutilizar `HybridRetriever` | `_retriever(args)` y `ChatUIApp.answer()` | Evitar duplicar recuperacion. | Mantiene coherencia con CLI. | Misma configuracion y trazabilidad. | Depende de indices existentes. | Preserva comportamiento RAG. |
| Reutilizar `OllamaRAGGenerator` | `_generator(args)` y `ChatUIApp.answer()` | Evitar duplicar generacion. | Mantiene prompts y contexto existentes. | Consistencia entre CLI y web. | La web espera respuesta completa, sin streaming. | Genera respuesta fundamentada. |
| Tema claro/oscuro con `localStorage` | `app.js`, clave `rag-chat-theme` | Mejorar experiencia visual. | Persistencia local minima. | No requiere backend. | No persiste historial ni configuracion server-side. | Sin impacto en RAG. |
| Exposicion con ngrok | `chat_ui_ngrok.py`, `ngrok.py` | Acceso externo temporal. | Tunel evita configurar red publica. | Util para demostraciones. | No es despliegue productivo; requiere ngrok. | Publica la misma interfaz RAG. |
| Obtencion automatica de URL publica | `wait_for_public_url()` | Evitar copiar URL manualmente. | Consulta API local de ngrok. | Mejora operativa. | Falla si la API local no responde. | Sin impacto en calidad RAG. |
| Host y puerto configurables | CLI `--host`, `--port` | Adaptar ejecucion local. | Parametros estandar de servidor. | Flexibilidad operativa. | Puerto ocupado o host incorrecto causan fallo. | Sin impacto en retrieval. |

## 15. Robustez, errores y casos limite

| Caso | Mecanismo real | Comportamiento | Impacto sobre usuario | Riesgo residual |
| --- | --- | --- | --- | --- |
| Consulta vacia en frontend | `if (!question) return;` | No se envia la peticion. | No aparece error; simplemente no ocurre nada. | Puede faltar feedback explicito. |
| Consulta vacia en backend | `ValueError` en `ChatUIApp.answer()`. | HTTP 500 con JSON `error`. | Se muestra mensaje de error. | El estado HTTP no distingue validacion de fallo interno. |
| Error de red | `catch` en `app.js`. | Mensaje visual `Error`. | Usuario ve que no se completo. | No hay reintento automatico. |
| Backend no iniciado | El navegador no puede cargar o enviar `fetch`. | Error de conexion del navegador. | La interfaz no esta disponible. | No hay pagina de fallback externa. |
| Indices inexistentes | Validacion en `HybridRetriever._validate_config()`. | Error al construir retriever. | El servidor puede no iniciar. | Requiere preparar indices antes. |
| Error BM25/embedding | `_safe_search()` captura y relanza salvo `allow_partial`. | Por defecto falla la consulta. | Error visible en la UI. | Si no se usa `--allow-partial`, no hay respuesta parcial. |
| Error de generacion | Excepcion en generador/cliente. | HTTP 500 con `error`. | Mensaje visual de error. | No se conserva detalle estructurado de causa. |
| Respuesta sin suficiente contexto | `OllamaRAGGenerator.answer()`. | Respuesta textual indicando falta de contexto fiable. | Usuario recibe respuesta de fallback. | Puede requerir revisar retrieval o indices. |
| Respuesta malformada de ngrok API | `NgrokStartupError`. | Se aborta arranque con tunel. | No se muestra URL publica. | Requiere diagnostico manual. |
| ngrok no encontrado | `_resolve_ngrok_executable()`. | `FileNotFoundError`. | No se inicia modo remoto. | Hay que instalar o pasar `--ngrok-bin`. |
| ngrok termina antes de publicar URL | `wait_for_public_url()`. | `NgrokStartupError` con salida del proceso si existe. | No hay tunel operativo. | La causa depende de ngrok/configuracion. |
| Puerto ocupado | Constructor de `ThreadingHTTPServer`. | Excepcion de sistema. | No inicia servidor. | Requiere cambiar `--port`. |
| Asset inexistente | `_asset_response()` intenta leer archivo. | Excepcion no capturada explicitamente. | Puede fallar la carga del recurso. | No hay respuesta JSON de error para assets faltantes. |

### Limitaciones actuales

Limitaciones justificables desde el codigo:

- La interfaz depende de un servidor local Python.
- El modo remoto depende de que el equipo local este encendido y conectado.
- El modo remoto depende de ngrok y su configuracion local.
- No hay autenticacion ni gestion de usuarios.
- No hay historial persistente de conversaciones.
- No hay despliegue persistente ni infraestructura productiva.
- No hay monitorizacion avanzada ni metricas web.
- No hay pruebas end-to-end de navegador verificadas en el repositorio.
- No hay rate limiting.
- No hay gestion multiusuario.
- No hay endpoint para cancelar una generacion en curso.
- La interfaz web no usa streaming, por lo que el usuario espera hasta recibir el JSON completo.
- La disponibilidad depende de los indices BM25/Chroma y de Ollama.

## 16. Uso operativo y ejemplos de ejecucion

| Accion | Comando real | Resultado esperado | Requisitos |
| --- | --- | --- | --- |
| Iniciar interfaz local con defaults de red | `python -m src.retrieval.hybrid.cli chat-ui --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai` | Servidor en `http://127.0.0.1:7860`. | Indices, Chroma, Ollama y dependencias. |
| Iniciar interfaz local en puerto especifico | `python -m src.retrieval.hybrid.cli chat-ui --host 127.0.0.1 --port 7860 --open-browser` | Servidor local y apertura opcional del navegador. | Defaults de indices validos o rutas por defecto existentes. |
| Publicar con ngrok | `python -m src.retrieval.hybrid.cli chat-ui --ngrok --host 127.0.0.1 --port 7860 --bm25-index data/indexes/bm25 --chroma-persist-dir data/indexes/chroma --chroma-collection rag_chunks_openai` | URL publica HTTPS impresa por consola. | ngrok instalado/autenticado, indices y Ollama. |
| Usar binario ngrok en ruta concreta | `python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-bin "C:\ruta\ngrok.exe"` | Tunel usando el ejecutable indicado. | Ruta valida al binario. |
| Usar region de ngrok | `python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-region eu` | Comando ngrok con `--region=eu`. | Soporte de region por ngrok. |
| Usar dominio reservado | `python -m src.retrieval.hybrid.cli chat-ui --ngrok --ngrok-domain tu-dominio.ngrok.app` | Comando ngrok con `--domain=...`. | Dominio configurado en cuenta ngrok. |
| Comprobar disponibilidad local | Abrir `http://127.0.0.1:7860/health` | JSON `{"ok": true}`. | Servidor activo. |
| Abrir interfaz local | Abrir `http://127.0.0.1:7860` | Pagina `RAG Chat`. | Servidor activo. |
| Abrir desde otro dispositivo | Abrir la URL HTTPS impresa por ngrok. | Misma interfaz servida a traves del tunel. | Tunel activo y URL vigente. |
| Detener servidor y tunel | Pulsar `Ctrl+C` en la terminal. | Cierre de servidor y proceso ngrok en modo `--ngrok`. | Terminal con proceso activo. |
| Ver ayuda del comando | `python -m src.retrieval.hybrid.cli chat-ui --help` | Lista de argumentos disponibles. | Entorno Python funcional. |

Los logs se emiten mediante `logging.basicConfig()` en `cli.py`, con formato `LEVEL: mensaje`. El nivel por defecto es `INFO` y puede ajustarse con `--log-level`.

## 17. Recomendaciones de evolucion futura

Las siguientes recomendaciones no son funcionalidades existentes; son propuestas derivadas de las limitaciones observadas.

| Mejora propuesta | Problema que resuelve | Componente afectado | Beneficio esperado | Coste o riesgo | Prioridad | Criterio de validacion |
| --- | --- | --- | --- | --- | --- | --- |
| Autenticacion de usuarios | Acceso abierto con URL ngrok. | Backend web y frontend. | Restringir uso a usuarios autorizados. | Gestion de credenciales y sesiones. | Alta | Acceso bloqueado sin credenciales validas. |
| Autorizacion por roles o niveles | Control fino sobre documentos. | Retrieval, filtros, backend. | Aplicar politicas corporativas. | Complejidad de modelo de permisos. | Alta | Usuarios con roles distintos ven resultados distintos. |
| Rate limiting | Uso abusivo de recursos. | Backend web. | Proteger Ollama, reranker e indices. | Posibles falsos positivos. | Alta | Limites verificables por IP/usuario. |
| Despliegue estable | Dependencia de equipo local. | Infraestructura. | Mayor disponibilidad. | Coste operativo. | Media | Servicio accesible tras reinicios controlados. |
| Reverse proxy con TLS y auth | Endurecer exposicion remota. | Infraestructura web. | Seguridad y control operativo. | Configuracion adicional. | Alta | Cabeceras, TLS y autenticacion verificados. |
| Persistencia opcional de conversaciones | Falta de historial duradero. | Frontend/backend/base de datos. | Mejor continuidad de uso. | Riesgo de almacenar informacion sensible. | Media | Historial recuperable con politicas de retencion. |
| Auditoria por usuario | Falta de trazabilidad individual. | Backend y almacenamiento. | Investigacion y cumplimiento. | Gestion de datos personales. | Alta | Registros asociados a identidad y timestamp. |
| Pruebas end-to-end | UI no validada en navegador real. | Tests. | Detectar regresiones visuales y de flujo. | Mantenimiento de tests. | Media | Test automatizado que envia pregunta simulada. |
| Cancelacion de consultas | Generaciones largas bloquean espera. | Frontend/backend/generador. | Mejor control del usuario. | Requiere gestionar procesos o abortos. | Baja | Boton cancelar detiene solicitud en curso. |
| Streaming en web | Espera hasta JSON completo. | Backend y frontend. | Respuesta progresiva. | Complejidad de protocolo. | Media | Tokens visibles incrementalmente. |
| Mejor visor de fuentes | Panel solo muestra snippets. | Frontend. | Mayor trazabilidad documental. | Necesidad de mapear paginas/documentos. | Media | Usuario abre fuente concreta desde resultado. |
| Observabilidad | Logs basicos. | Backend e infraestructura. | Diagnostico de errores y rendimiento. | Coste de instrumentacion. | Media | Metricas de latencia y errores disponibles. |

## 18. Conclusion

La interfaz web convierte el sistema RAG de una herramienta operable principalmente mediante CLI en una aplicacion consultable desde navegador. Su funcion es presentar un formulario de consulta, enviar la pregunta al backend, invocar el retrieval hibrido y la generacion con Ollama, y representar la respuesta junto con fuentes recuperadas y metadatos de trazabilidad.

La implementacion se caracteriza por su sencillez y bajo acoplamiento. El frontend utiliza HTML, CSS y JavaScript nativo. El backend utiliza `ThreadingHTTPServer` de la libreria estandar de Python. La comunicacion se realiza mediante una peticion HTTP convencional a `POST /api/answer`, sin streaming ni WebSockets. La capa web no reimplementa el RAG: reutiliza `HybridRetriever` y `OllamaRAGGenerator`.

La exposicion mediante ngrok permite demostrar el sistema desde otros dispositivos mediante una URL publica temporal. Esta decision resuelve un problema operativo frecuente en fases de prueba: acceder al servidor local sin desplegar infraestructura. No obstante, implica riesgos y limitaciones relevantes, especialmente porque el proyecto no implementa autenticacion, sesiones, rate limiting ni control de usuarios.

Para evolucionar hacia una solucion corporativa estable seria necesario incorporar controles de acceso, auditoria, despliegue permanente, observabilidad, politicas de seguridad y pruebas end-to-end. En su estado actual, la interfaz web y el tunel ngrok son adecuados para uso local, validacion funcional y demostraciones controladas, siempre que se tenga presente que exponer un RAG corporativo sin autenticacion propia no equivale a un despliegue productivo seguro.

## Comprobacion final

- Rutas verificadas: `src/retrieval/hybrid/chat_ui.py`, `src/retrieval/hybrid/chat_ui_ngrok.py`, `src/retrieval/hybrid/ngrok.py`, `src/retrieval/hybrid/chat_ui_assets/index.html`, `src/retrieval/hybrid/chat_ui_assets/app.js`, `src/retrieval/hybrid/chat_ui_assets/styles.css`, `src/retrieval/hybrid/cli.py`, `src/retrieval/hybrid/retriever.py`, `src/generation/ollama/generator.py`, `src/generation/ollama/config.py`, `src/generation/ollama/context.py`, `.env.example`, `requirements.txt`, `tests/test_chat_ui.py` y `tests/test_ngrok_tunnel.py`.
- Endpoints verificados: `GET /`, `GET /index.html`, `GET /health`, `GET /assets/styles.css`, `GET /assets/app.js`, `POST /api/answer`.
- Formato de peticion verificado: JSON con campo `question`.
- Formato de respuesta verificado: `question`, `answer`, `model`, `sources`, `omitted_chunks`, `retrieved` y `diagnostics`.
- Mecanismos no verificados como existentes: autenticacion, sesiones, CORS explicito, rate limiting, persistencia de conversaciones, WebSockets, SSE y streaming web.
- Aspecto pendiente de confirmar por entorno: instalacion, autenticacion y configuracion local de ngrok fuera del repositorio.
- Diferenciacion establecida: ejecucion local, tunel temporal de ngrok y despliegue productivo no implementado.
