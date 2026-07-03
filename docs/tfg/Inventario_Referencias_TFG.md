# Inventario de referencias del TFG

## Criterio y estilo

La memoria no contenia un sistema consolidado de citas ni una bibliografia previa. Se adopta el estilo IEEE numerado para el apartado 5.21. Las publicaciones academicas se han contrastado con las actas, editoriales o repositorios institucionales correspondientes. Las tecnologias se respaldan mediante documentacion oficial o, cuando no existe una publicacion formal mas adecuada para la implementacion concreta, mediante el repositorio o la ficha oficial del proyecto.

Fecha de verificacion de fuentes web: 27 de junio de 2026.

## Inventario

| Concepto, tecnologia o afirmacion | Apartado de la memoria | Fuente necesaria | Fuente localizada | Tipo de fuente | Estado |
| --------------------------------- | ---------------------- | ---------------- | ----------------- | -------------- | ------ |
| Arquitectura Transformer como fundamento de modelos de lenguaje modernos | 5.7, 5.12 y 5.19 | Articulo original | A. Vaswani et al., "Attention Is All You Need," NeurIPS 2017, pp. 5998-6008, https://proceedings.neurips.cc/paper/7181-attention-is-all | Articulo cientifico original | Verificada y apta para citar. |
| Recuperacion aumentada mediante generacion | 5.7, 5.8, 5.9, 5.11 y 5.19 | Articulo original de RAG | P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," NeurIPS 2020, pp. 9459-9474, https://proceedings.neurips.cc/paper/2020/hash/6b493230-Abstract.html | Articulo cientifico original | Verificada y apta para citar. |
| Fundamento probabilistico y formulacion BM25 | 5.7, 5.9, 5.11, 5.12 y 5.19 | Publicacion academica reconocida | S. Robertson y H. Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond," 2009, doi: 10.1561/1500000019 | Articulo academico de revision | Verificada y apta para citar. |
| Recuperacion densa mediante representaciones vectoriales | 5.7, 5.9, 5.11, 5.12 y 5.19 | Articulo cientifico sobre dense retrieval | V. Karpukhin et al., "Dense Passage Retrieval for Open-Domain Question Answering," EMNLP 2020, doi: 10.18653/v1/2020.emnlp-main.550 | Articulo cientifico original | Verificada y apta para citar. |
| Complementariedad de recuperacion lexica y semantica | 5.11, 5.12, 5.18 y 5.19 | Fuentes primarias de ambos enfoques | Robertson y Zaragoza (BM25) y Karpukhin et al. (DPR) | Sintesis de fuentes academicas primarias | Verificada y apta para citar. |
| Reciprocal Rank Fusion | 5.9, 5.11, 5.12, 5.14, 5.18 y 5.19 | Articulo original de RRF | G. V. Cormack, C. L. A. Clarke y S. Buettcher, "Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods," SIGIR 2009, doi: 10.1145/1571941.1572114 | Articulo cientifico original | Verificada y apta para citar. |
| Re-ranking neural de pares consulta-pasaje | 5.9, 5.11, 5.12, 5.14 y 5.19 | Publicacion primaria sobre re-ranking con Transformer | R. Nogueira y K. Cho, "Passage Re-ranking with BERT," arXiv:1901.04085, 2019 | Prepublicacion academica primaria | Verificada y apta para citar. |
| API de OpenAI para extraccion y limpieza con texto e imagenes | 5.9, 5.12, 5.14, 5.15 y 5.17 | Documentacion oficial del proveedor | OpenAI, "Responses API Reference" e "Images and vision," https://platform.openai.com/docs/ | Documentacion oficial | Verificada y apta para citar. |
| Modelo `text-embedding-3-large` y embeddings de OpenAI | 5.9, 5.12, 5.13, 5.14 y 5.17 | Documentacion oficial del modelo y API | OpenAI, "text-embedding-3-large Model" y "Vector embeddings," https://platform.openai.com/docs/models/text-embedding-3-large | Documentacion oficial del proveedor | Verificada y apta para citar. |
| Persistencia vectorial mediante Chroma | 5.9, 5.11, 5.12, 5.14, 5.15 y 5.17 | Documentacion oficial de colecciones y cliente persistente | Chroma, "Manage Collections" y referencia del cliente Python, https://docs.trychroma.com/docs/collections/manage-collections | Documentacion oficial del proyecto | Verificada y apta para citar. |
| Modelo `BAAI/bge-reranker-v2-m3` y biblioteca FlagEmbedding | 5.9, 5.12, 5.14, 5.16 y 5.17 | Ficha oficial del modelo y repositorio oficial | BAAI, ficha `bge-reranker-v2-m3`, https://huggingface.co/BAAI/bge-reranker-v2-m3; FlagOpen, FlagEmbedding | Ficha oficial de modelo y repositorio oficial | Verificada y apta para citar. |
| Generacion local mediante endpoint `/api/chat` de Ollama | 5.9, 5.12, 5.14, 5.17 y 5.19 | Documentacion oficial de la API | Ollama, "Generate a chat message," https://docs.ollama.com/api/chat | Documentacion oficial | Verificada y apta para citar. |
| Renderizado y tratamiento de paginas PDF mediante PyMuPDF | 5.9, 5.12, 5.14 y 5.17 | Documentacion oficial de paginas y documentos | Artifex, "PyMuPDF Documentation: Tutorial," https://pymupdf.readthedocs.io/en/latest/tutorial.html | Documentacion oficial | Verificada y apta para citar. |
| Implementacion Python de BM25 usada por el repositorio | 5.12 y 5.14 | Repositorio oficial de la biblioteca | D. Brown, `rank_bm25`, https://github.com/dorianbrown/rank_bm25 | Repositorio oficial | Verificada y apta para citar. |
| Servidor web local con `ThreadingHTTPServer` | 5.12, 5.14 y 5.17 | Documentacion oficial de Python 3.11 | Python Software Foundation, "http.server - HTTP servers," https://docs.python.org/3.11/library/http.server.html | Documentacion oficial | Verificada y apta para citar. |
| Exposicion temporal de localhost mediante ngrok | 5.12, 5.14, 5.17 y 5.20 | Documentacion oficial de tuneles | ngrok, "Secure Tunnels," https://ngrok.com/docs/guides/share-localhost/tunnels | Documentacion oficial del proveedor | Verificada y apta para citar. |
| Suite automatizada con `unittest` | 5.12, 5.14, 5.16 y 5.17 | Documentacion oficial de Python 3.11 | Python Software Foundation, "unittest - Unit testing framework," https://docs.python.org/3.11/library/unittest.html | Documentacion oficial | Verificada y apta para citar. |
| Framework funcional de agentes | Contexto conceptual y 5.20 | Fuente sobre una implementacion real | No existe `src/agents/` funcional ni proveedor de agentes integrado | No aplicable al estado actual | No debe incluirse porque no forma parte de la implementacion. |
| Ingesta Word, HTML o TXT | 5.8 y 5.20 como fuera de alcance o futuro | Documentacion de una implementacion real | No hay ingesta funcional no PDF | No aplicable al estado actual | No debe incluirse porque no forma parte de la implementacion. |
| Despliegue productivo, autenticacion y roles | 5.13, 5.15 y 5.20 como ausencia o futuro | Fuente de la solucion concreta implantada | No existe despliegue ni sistema de identidad implementado | No aplicable al estado actual | No debe incluirse porque no forma parte de la implementacion. |
| Politica corporativa de niveles A-D | 5.13 y 5.15 | Documento corporativo autorizado o confirmacion del autor | Solo existe la implementacion tecnica en el repositorio | Fuente interna no disponible | Requiere confirmacion del autor. |

## Puntos de insercion de citas recomendados

La incorporacion de estas citas exige una revision posterior de los apartados indicados; no se modifican durante la redaccion de 5.21.

| Apartado | Punto recomendado | Referencias previstas |
| -------- | ----------------- | --------------------- |
| 5.7 | Definicion de Transformer, modelos de lenguaje, RAG, recuperacion lexica y vectorial | [1]-[5] |
| 5.8-5.9 | Presentacion del enfoque RAG, BM25, embeddings, RRF y re-ranking | [2]-[7] |
| 5.11 | Justificacion conceptual de los flujos de retrieval y fusion | [2]-[6] |
| 5.12 | Primera mencion academica u oficial de cada tecnologia externa | [3], [6]-[18] |
| 5.14-5.15 | Contratos que dependen de Chroma, OpenAI, PyMuPDF, Ollama y servidor HTTP | [7]-[10], [13], [14], [16] |
| 5.16 | Descripcion de `unittest` y distincion entre pruebas y evaluacion | [18] |
| 5.17 | Requisitos y uso de OpenAI, Chroma, Ollama, servidor local y ngrok | [7]-[10], [13], [16]-[18] |
| 5.18-5.20 | Afirmaciones de sintesis sobre retrieval hibrido, RRF y re-ranking | [3]-[7] |

## Fuentes excluidas

- Blogs, foros, videos y paginas de marketing, al existir articulos originales o documentacion oficial.
- Documentos corporativos del corpus, porque no estan autorizados como referencias publicas y pueden contener informacion sensible.
- Dependencias auxiliares como `python-dotenv`, `tenacity`, `tqdm`, `rich`, Pillow, Torch o Transformers como entradas independientes: aparecen en la instalacion, pero no requieren una referencia propia para fundamentar las decisiones centrales descritas.
- Modelos, agentes, bases de datos o proveedores que no forman parte del flujo verificado.
