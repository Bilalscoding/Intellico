# Backend Cloud Migration Audit

## 1. Executive Summary

The backend is a Flask API for an AI-powered research paper analyzer. It accepts PDF uploads, extracts paper text, chunks and embeds that text for retrieval, stores paper/chunk data in MongoDB, answers questions with RAG, summarizes paper text, and generates flowchart SVGs from extracted keyword relationships.

The backend framework is Flask. The current local generation model is `Qwen/Qwen2.5-1.5B-Instruct`, optionally combined with a PEFT/LoRA adapter from a local path or a Hugging Face repository. The embedding model default is `BAAI/bge-small-en-v1.5`.

The current model architecture effectively requires a GPU for reliable operation because `LocalModel` loads the LLM immediately with 4-bit BitsAndBytes quantization, `device_map="auto"`, and a max-memory map that includes GPU device `0`. CPU-only operation is not explicitly supported. The embedding model can usually run on CPU, but the local Qwen generation path is likely too slow or may fail on a no-GPU laptop.

It is not realistic to rely on the current backend as-is on a no-GPU laptop for a demo. The best migration direction is to keep Flask, MongoDB, PDF processing, embeddings, RAG retrieval, and existing API routes on the laptop, while moving LLM generation to a cloud endpoint. The safest student-project design is a model backend switch such as `MODEL_BACKEND=local|remote|mock`, with a remote OpenAI-compatible client as the primary cloud path, local GPU mode preserved, and deterministic mock mode for demo fallback.

## 2. Current Backend Structure

Important backend files and folders:

| Path | Purpose |
| --- | --- |
| `backend/app/main.py` | Creates the Flask app, loads `.env`, registers API routes, defines `/health`, and runs the development server. |
| `backend/app/controllers.py` | Active Flask API route definitions for upload, Q&A, summary, and flowchart. |
| `backend/app/services.py` | Older/stub route module; not used by `main.py` in the current code path. |
| `backend/app/config.py` | Reads runtime configuration from environment variables. |
| `backend/app/pdf_processor.py` | Saves uploaded PDFs, extracts text with `pdfplumber` or `PyPDF2`, and detects paper sections. |
| `backend/app/paper_analyzer.py` | Main orchestrator connecting embeddings, MongoDB vector storage, RAG, model inference, and flowchart generation. |
| `backend/app/rag/chunker.py` | Splits section text into overlapping chunks. |
| `backend/app/rag/embedder.py` | Loads a SentenceTransformers embedding model and creates embeddings. |
| `backend/app/rag/vector_store.py` | Stores paper metadata and embedded chunks in MongoDB and retrieves similar chunks with in-process cosine similarity. |
| `backend/app/rag/retriever.py` | Embeds questions and retrieves relevant chunks from `VectorStore`. |
| `backend/app/rag/rag_chain.py` | Orchestrates retrieval and context formatting for Q&A. |
| `backend/app/models/local_model.py` | Loads the local Hugging Face causal LM and optional PEFT adapter; performs text generation. |
| `backend/app/models/model_router.py` | Provides task-level methods such as answer, summarize, metadata extraction, and keyword relationship extraction. |
| `backend/app/models/prompt_templates.py` | Builds ChatML-style prompts for Qwen tasks. |
| `backend/app/flowchart/generator.py` | Builds flowchart output from extracted keywords and relationships. |
| `backend/app/flowchart/keyword_relationship_extractor.py` | Calls the model to extract keywords and concept relationships, then parses JSON/text output. |
| `backend/app/flowchart/mermaid_renderer.py` | Converts terms to Mermaid syntax and renders SVG/PNG through `mermaid.ink`. |
| `backend/app/flowchart/graphviz_renderer.py` | Alternative Graphviz renderer for SVG/PNG/PDF output. |
| `backend/app/database/schema.py` | Reference MongoDB schema/index definitions. |
| `backend/training/` | QLoRA fine-tuning, evaluation, testing, and Hugging Face Hub helper scripts. |
| `backend/training/train_qlora.py` | Main QLoRA fine-tuning script. |
| `backend/training/config.py` | Training hyperparameters, LoRA settings, quantization settings, and data paths. |
| `backend/requirements.txt` | Backend Python dependencies. |
| `backend/Dockerfile` | Backend container image using Python 3.11 slim and gunicorn. |
| `docker-compose.yml` | Defines frontend, backend, MongoDB, shared network, ports, env file, and storage volume. |
| `BACKEND_SETUP_GUIDE.md` | Manual backend setup and run instructions. |
| `QUICK_START_BACKEND.md` | Short backend startup guide. |
| `IMPLEMENTATION.md` | Architecture overview for training, RAG, flowchart generation, and API endpoints. |
| `FIX_STORAGE_PERMISSIONS.md` | Notes on storage directory permissions and absolute path workaround. |
| `.env.example` | Not confirmed from code scan. No `.env.example` file was found in the repository scan. |

## 3. Current Technology Stack

| Area | Current technology |
| --- | --- |
| Backend framework | Flask with Flask-CORS. |
| Python version | Docker uses `python:3.11-slim`; setup docs say Python 3.11+. |
| Database | MongoDB through `pymongo`. |
| PDF processing | `pdfplumber` first, fallback to `PyPDF2`. |
| Embedding model/library | `sentence-transformers`, default `BAAI/bge-small-en-v1.5`. |
| Vector storage approach | MongoDB collections store embeddings as arrays; similarity is computed in Python with NumPy cosine similarity after fetching chunks. |
| LLM/model library | Hugging Face `transformers`, `torch`, `accelerate`, `bitsandbytes`, and `peft`. |
| Fine-tuning approach | QLoRA/LoRA adapters with PEFT; training script uses 4-bit quantization and LoRA target modules. |
| Flowchart rendering method | Mermaid through `mermaid.ink` by default; Graphviz renderer exists. |
| Docker support | Backend, frontend, and MongoDB services exist in `docker-compose.yml`; backend image uses gunicorn. |
| Frontend connection assumptions | Frontend is currently a minimal React/Vite app. Docker/nginx tries to proxy `/api/` to backend, but the proxy points to `backend:2750` while the backend container listens on `5000`. |

## 4. Current Startup Process

Supported local startup commands from repository documentation:

```bash
cd backend
pip install -r requirements.txt
python -m app.main
```

Supported production/gunicorn command from repository documentation:

```bash
cd backend
gunicorn --bind 0.0.0.0:2750 --workers 4 --threads 4 app.main:app
```

Supported Docker command from repository documentation:

```bash
docker compose up -d --build
```

Backend Dockerfile command:

```bash
gunicorn --bind 0.0.0.0:5000 app.main:app --workers 4 --threads 4
```

MongoDB setup supported by docs:

```bash
docker run -d -p 27017:27017 --name mongo mongo:6.0
docker run -d -p 27018:27017 --name mongo mongo:6.0
```

Required or expected environment variables:

- `MONGO_URI`: MongoDB connection string. The app defaults to `mongodb://localhost:27018/`.
- `ADAPTER_PATH`: Optional adapter path or Hugging Face repo ID for fine-tuned behavior.
- `USE_HUGGINGFACE_REPO`: Required if `ADAPTER_PATH` is a Hugging Face repo ID.
- `HUGGINGFACE_TOKEN`: Required only for private Hugging Face adapter repos.
- `BASE_MODEL_NAME`: Optional; defaults to `Qwen/Qwen2.5-1.5B-Instruct`.
- `FLASK_HOST`, `FLASK_PORT`, `FLASK_DEBUG`: Optional local development server settings.
- `STORAGE_PATH`: Optional; defaults to `./storage`.

Required storage directory:

- Docs say to create `backend/storage`.
- Code creates the directory automatically in `PDFProcessor.__init__`.
- In Docker, `STORAGE_PATH=/app/storage` and `./backend/storage:/app/storage` is mounted.

Host and port:

- Local development defaults to `0.0.0.0:2750`.
- Backend Docker container listens on `0.0.0.0:5000`; host port maps `2750:5000`.

Health check route:

- `GET /health`

Startup behavior that loads the model immediately:

- `main.py` imports `register_routes` from `controllers.py`.
- `controllers.py` creates `config`, `pdf_processor`, and `paper_analyzer` at module import time.
- `PaperAnalyzer.__init__` creates `Embedder`, `VectorStore`, `ModelRouter`, and flowchart components.
- `ModelRouter.__init__` immediately creates `LocalModel`.
- `LocalModel.__init__` immediately calls `_load_model()`.

Therefore the embedding model, MongoDB connection/index setup, and local LLM load happen before the server can fully start.

## 5. Environment Variables

Only variable names and purposes are listed. Secret values were not printed or inspected.

| Variable name | Purpose | Required or optional | Current behavior | Cloud-migration relevance |
| --- | --- | --- | --- | --- |
| `ADAPTER_PATH` | Local adapter path or Hugging Face adapter repo ID. | Optional for base model; required for fine-tuned adapter. | Read by `Config`; passed to `ModelRouter`; adapter loads locally if present. | Preserve for local GPU mode; remote mode should avoid loading it locally. |
| `USE_HUGGINGFACE_REPO` | Treat `ADAPTER_PATH` as Hugging Face repo ID. | Optional; required when adapter is on Hugging Face. | Read by `Config` and `PaperAnalyzer`; controls PEFT adapter load source. | Preserve for local GPU mode only. |
| `HUGGINGFACE_TOKEN` | Token for private Hugging Face model/adapter access. | Optional unless private repo is used. | Passed to PEFT adapter load in local model path. | Keep secret in `.env`; may also be needed by a remote deployment, but should not be exposed through `/health`. |
| `BASE_MODEL_NAME` | Base Hugging Face causal LM name. | Optional. | Defaults to `Qwen/Qwen2.5-1.5B-Instruct`. | Preserve for local GPU mode; remote mode may use a separate remote model name if needed. |
| `MONGO_URI` | MongoDB connection string. | Optional by code, practically required. | Defaults to `mongodb://localhost:27018/`; used by `VectorStore`. | Still required on laptop unless MongoDB is also moved to cloud. |
| `FLASK_HOST` | Flask development server host. | Optional. | Defaults to `0.0.0.0`. | No direct model migration impact. |
| `FLASK_PORT` | Flask development server port. | Optional. | Defaults to `2750`. | Existing frontend/API assumptions should remain stable. |
| `FLASK_DEBUG` | Flask debug flag. | Optional. | Defaults to `false`. | Should remain false for demos with secrets. |
| `STORAGE_PATH` | Directory for uploaded PDFs. | Optional. | Defaults to `./storage`; relative path is converted under `backend/`. | Keep local; should be absolute or container-mounted for predictable demos. |
| `EMBEDDING_MODEL` | Intended embedding model selector. | Optional. | Read by `Config`, but `PaperAnalyzer` currently calls `Embedder()` without passing it. | Should be wired if making config cleanup; not required for remote LLM migration. |
| `CHUNK_SIZE` | Intended chunk word size. | Optional. | Read by `Config`, but `PaperAnalyzer` hardcodes `512`. | Low priority cleanup. |
| `CHUNK_OVERLAP` | Intended chunk overlap. | Optional. | Read by `Config`, but `PaperAnalyzer` hardcodes `50`. | Low priority cleanup. |
| `TOP_K_CHUNKS` | Intended number of RAG chunks. | Optional. | Read by `Config`, but `PaperAnalyzer.answer_question` hardcodes `top_k=5`. | Useful to expose for cloud prompt size/cost control. |
| `FLOWCHART_RENDERER` | Intended `mermaid` or `graphviz` renderer selector. | Optional. | Read by `Config`, but `PaperAnalyzer` hardcodes `renderer_type="mermaid"`. | Low priority cleanup. |
| `FLOWCHART_API_URL` | Compose-only variable, likely intended for external flowchart service. | Optional/unused. | Passed in Docker compose but not read by backend code. | Do not reuse for LLM remote inference; it is semantically different. |
| `MONGO_INITDB_ROOT_USERNAME` | MongoDB container root username. | Required if compose expects auth. | Passed to MongoDB container by compose. | If set, `MONGO_URI` must include matching auth details. |
| `MONGO_INITDB_ROOT_PASSWORD` | MongoDB container root password. | Required if compose expects auth. | Passed to MongoDB container by compose. | Secret; never expose in logs or health output. |
| `VITE_API_URL` | Frontend API URL assumption in compose. | Optional. | Set in compose, but current frontend code does not use it. | Frontend API path should remain unchanged. |
| `REACT_APP_API_URL` | Frontend Docker ARG/ENV. | Optional. | Set in frontend Dockerfile, but Vite convention usually expects `VITE_*`. | Frontend cleanup only. |
| `FLASK_APP` | Flask app import path in Docker image. | Optional. | Set to `app.main` in backend Dockerfile. | No direct model migration impact. |
| `FLASK_ENV` | Flask environment in Docker image. | Optional. | Set to `production` in backend Dockerfile. | No direct model migration impact. |
| `PYTORCH_CUDA_ALLOC_CONF` | PyTorch CUDA allocator setting. | Optional. | Set by `main.py` default before torch imports. | Local GPU-only tuning; should not be needed in remote/mock mode. |
| `EVAL_RUNS` | Training/evaluation script latency runs. | Optional, training-only. | Read by `backend/training/evaluate_model.py`. | Not runtime migration relevant. |
| `EVAL_DURATION` | Training/evaluation throughput duration. | Optional, training-only. | Read by `backend/training/evaluate_model.py`. | Not runtime migration relevant. |
| `TRAINING_DATA_DIR` | Evaluation training data directory override. | Optional, training-only. | Read by `backend/training/evaluate_model.py`. | Not runtime migration relevant. |
| `EVAL_NUM_PAPERS` | Number of papers for evaluation. | Optional, training-only. | Read by `backend/training/evaluate_model.py`. | Not runtime migration relevant. |
| `EVAL_TASKS` | Comma-separated evaluation tasks. | Optional, training-only. | Read by `backend/training/evaluate_model.py`. | Not runtime migration relevant. |

Model API variables for remote inference do not currently exist. Not confirmed from code scan.

## 6. API Route Map

Active routes from actual source code:

| Method | Path | Source file | Controller/function | Request body or params | Response format | Uses model | Uses MongoDB | Uses file storage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `GET` | `/health` | `backend/app/main.py` | `health` | None | JSON with server, model, and MongoDB status/config fields | Checks model object state; does not generate | Indirectly reports config only | No |
| `POST` | `/api/upload` | `backend/app/controllers.py` | `upload` | Multipart form field `file` | JSON: `paper_id`, `status`, `data.filename`, `word_count`, `page_count`, `sections`, `metadata` | Yes, extracts metadata after indexing | Yes, stores paper and chunks | Yes, saves PDF |
| `POST` | `/api/qa/<paper_id>` | `backend/app/controllers.py` | `qa` | Path `paper_id`; JSON body `{"question": "..."}` | JSON: `paper_id`, `question`, `answer`, `num_chunks_used` | Yes, RAG answer generation | Yes, retrieves chunks | No direct file read/write |
| `GET` | `/api/summarize/<paper_id>` | `backend/app/controllers.py` | `summarize` | Path `paper_id` | JSON: `paper_id`, `summary`; 404 JSON if no chunks | Yes, summary generation | Yes, retrieves chunks | No direct file read/write |
| `GET` | `/api/flowchart/<paper_id>` | `backend/app/controllers.py` | `flowchart` | Path `paper_id` | `image/svg+xml` file response; JSON error on failure | Yes, keyword relationship extraction | Yes, retrieves chunks | No direct file read/write |

Inactive/stale route definitions exist in `backend/app/services.py`, but `main.py` imports routes from `controllers.py`, not `services.py`.

## 7. Full Data Flow

### PDF Upload Flow

1. User sends `POST /api/upload` with multipart field `file`.
2. Backend creates a UUID `paper_id`.
3. `PDFProcessor.process_pdf` saves the uploaded PDF to `STORAGE_PATH` as `<paper_id>.pdf`.
4. `PDFProcessor.extract_text` extracts text with `pdfplumber`; if that fails, it falls back to `PyPDF2`.
5. `PDFProcessor.identify_sections` uses regex section headers to identify abstract, introduction, methodology, results, discussion, conclusion, references, or falls back to `content`.
6. `PaperAnalyzer.index_paper` stores paper metadata in MongoDB.
7. `TextChunker.chunk_by_sections` chunks section text.
8. `Embedder.embed_chunks` creates embeddings for chunks using SentenceTransformers.
9. `VectorStore.store_chunks` stores chunk text, embeddings, section names, and counts in MongoDB.
10. `PaperAnalyzer.extract_metadata` builds a metadata prompt and calls the local model.
11. Backend returns JSON with paper ID, file/page/word metadata, sections, and extracted metadata.

### Q&A Flow

1. User sends `POST /api/qa/<paper_id>` with JSON `{"question": "..."}`.
2. `RAGChain.query` calls `Retriever.retrieve`.
3. `Retriever` embeds the user question.
4. `VectorStore.retrieve_similar` fetches chunks from MongoDB, computes cosine similarity in Python, sorts, and returns top chunks.
5. `Retriever.format_context` formats retrieved chunks into prompt context.
6. `ModelRouter.answer_question` builds a ChatML Q&A prompt through `PromptTemplates.question_answering`.
7. `LocalModel.generate` calls Hugging Face `model.generate`.
8. Backend returns the answer and number of chunks used.

### Summarization Flow

1. User sends `GET /api/summarize/<paper_id>`.
2. Backend retrieves all chunks for the paper from MongoDB.
3. It prefers a chunk whose section is `abstract`; otherwise it uses the first chunk truncated to 1000 characters.
4. `ModelRouter.summarize` truncates text to 2000 characters if needed.
5. `PromptTemplates.summarization` builds the summary prompt.
6. `LocalModel.generate` calls the model.
7. Backend returns JSON with the summary.

### Flowchart Flow

1. User sends `GET /api/flowchart/<paper_id>`.
2. Backend retrieves paper chunks from MongoDB.
3. `PaperAnalyzer.generate_flowchart` reconstructs section text and full text from chunks.
4. `FlowchartGenerator.generate` asks `KeywordRelationshipExtractor` for keywords and relationships.
5. `KeywordRelationshipExtractor.extract_keywords_and_relationships` prioritizes abstract, introduction, methodology, and results if present, truncates text to 4000 characters, then calls `ModelRouter.extract_keyword_relationships`.
6. The model response is parsed as JSON or text into keywords and relationships.
7. `FlowchartGenerator` builds a concept flow.
8. `MermaidRenderer` converts terms to Mermaid syntax.
9. `MermaidRenderer.render` calls the external `https://mermaid.ink` API to render SVG by default.
10. Backend returns SVG bytes with `image/svg+xml`.

Graphviz rendering exists in code, but current `PaperAnalyzer` hardcodes Mermaid. Config-driven Graphviz selection is not confirmed from code scan.

## 8. Model Inference Audit

| Question | Finding |
| --- | --- |
| Which file loads the model? | `backend/app/models/local_model.py`, inside `LocalModel._load_model()`. |
| Which class/function performs generation? | `LocalModel.generate()` performs tokenizer call, `model.generate()`, and response decoding. |
| Which function builds prompts? | `backend/app/models/prompt_templates.py`, class `PromptTemplates`. |
| Does the model load at import time or app startup? | Yes. `controllers.py` constructs `PaperAnalyzer` at import time, which constructs `ModelRouter`, which constructs `LocalModel`, which immediately loads the model. |
| Is CUDA/GPU hardcoded? | CUDA is not strictly hardcoded for generation, but the loading path hardcodes 4-bit BitsAndBytes quantization, `device_map="auto"`, and `max_memory={0: "4000MB", "cpu": "8000MB"}`. This strongly assumes a GPU device exists. |
| Does CPU fallback exist? | No explicit safe CPU fallback is implemented. The `device` argument exists in `LocalModel.__init__` but is not used in `from_pretrained`. |
| Does mock/demo mode exist? | No. Not confirmed from code scan. |
| Does remote API mode already exist? | No. Not confirmed from code scan. |
| Is Hugging Face local/repo loading used? | Yes. Base model loads via `AutoTokenizer.from_pretrained` and `AutoModelForCausalLM.from_pretrained`. PEFT adapter can load from local path or Hugging Face repo. |
| Is Hugging Face remote inference API used? | No. The code downloads/loads models locally; it does not call the Hugging Face Inference API. |
| Is OpenAI-compatible API support present? | No. Not confirmed from code scan. |
| Are generation settings configurable? | `LocalModel.generate` accepts `max_new_tokens`, `temperature`, `top_p`, `do_sample`, but callers pass hardcoded values. No environment variables currently configure max tokens, temperature, top_p, or top_k. |

Current model architecture classification: **Local-only**.

Reason: the code has Hugging Face Hub loading support for model/adapter artifacts, but all inference happens in-process through local `transformers` and `torch`. There is no abstraction for remote model calls, no remote endpoint variables, and no mock backend. `ModelRouter` always creates `LocalModel`.

## 9. No-GPU Laptop Risk Assessment

Expected behavior on a no-GPU laptop:

- The server may fail before startup completes because the local model is loaded immediately and uses 4-bit BitsAndBytes quantization with a GPU-oriented max-memory map.
- If MongoDB is unavailable, startup can also fail or block during index creation before model loading.
- If model loading somehow succeeds on CPU, Qwen2.5-1.5B generation will likely be slow for interactive demo use.
- The embedding model can generally run on CPU, but it may download model files if not cached and can still add startup/upload latency.
- Upload can become slow because it does PDF extraction, embedding, MongoDB writes, and metadata extraction with the LLM.
- Q&A can become slow because it embeds the question, performs Python-side similarity over MongoDB chunks, and calls the LLM.
- Summarization can become slow because it calls the LLM.
- Flowchart generation is highest latency because it calls the LLM for keyword relationships and then calls the external `mermaid.ink` API.
- Memory risk is high because the LLM is loaded in-process. Docker/gunicorn with 4 workers is especially risky because each worker can load its own model copy.
- Timeout risk is high for upload, Q&A, summary, and flowchart routes under CPU generation.
- Demo risk is high: if local model load fails, even `/health` may not be reachable because the app fails during import/startup.

Routes likely to work only if startup succeeds:

- `GET /health`: should work after startup, but currently reports some model/Mongo config details and should be sanitized.
- Static frontend container: independent, but current frontend is minimal.

Routes likely to fail or become slow:

- `POST /api/upload`: slow/failure risk due embedding and metadata LLM call.
- `POST /api/qa/<paper_id>`: slow/failure risk due LLM generation.
- `GET /api/summarize/<paper_id>`: slow/failure risk due LLM generation.
- `GET /api/flowchart/<paper_id>`: slow/failure risk due LLM generation plus external Mermaid API dependency.

## 10. Cloud Inference Options

| Option | Difficulty | Cost control | Code changes needed | Demo reliability | Best use case |
| --- | --- | --- | --- | --- | --- |
| Option A: RunPod GPU Endpoint | Medium | Good if endpoint can be stopped when not used; costs depend on GPU uptime/serverless settings. | Add remote client; ideally use an OpenAI-compatible vLLM/TGI server on RunPod. | Good if endpoint is warm; cold starts can affect demos. | Student demo needing custom model/adapter on rented GPU with control over runtime. |
| Option B: Hugging Face Inference Endpoint | Medium | Good but can be more expensive for always-on dedicated endpoints; easy token-based auth. | Add remote client for HF/TGI or OpenAI-compatible endpoint format depending deployment. | Good for managed endpoint; cold start/scale-to-zero settings must be tested. | Managed deployment of HF model artifacts with less server maintenance. |
| Option C: vLLM OpenAI-Compatible Server on Cloud GPU | Medium | Good if hosted on RunPod/VM and shut down after demos; may need GPU memory sizing. | Add OpenAI-compatible chat completions client; keep prompts mostly unchanged. | Very good when endpoint is already running and warmed. | Best fit for preserving route behavior while moving only generation to cloud. |
| Option D: Modal or Replicate | Medium to high | Good per-use/serverless control; platform-specific packaging. | Add provider-specific client and deployment wrapper; adapter loading may need extra work. | Good after setup, but less transparent for debugging than a simple vLLM endpoint. | Occasional demos or serverless inference where platform packaging is acceptable. |
| Option E: CPU-only local mode | Low code difficulty, high runtime risk | No cloud cost but high time cost and poor UX. | Maybe add CPU flags and reduce workers/tokens, but still risky. | Poor for live demos. | Emergency fallback for non-generation features or tiny/mock responses only. |

## 11. Recommended Architecture

Recommended architecture: **Laptop Flask backend + local MongoDB/storage/embeddings + remote OpenAI-compatible model endpoint on a cloud GPU, with local and mock modes preserved.**

What runs on the laptop:

- Flask backend and existing API routes.
- PDF upload and text extraction.
- Local file storage under a predictable `STORAGE_PATH`.
- MongoDB, either local Docker MongoDB or a managed MongoDB URI.
- SentenceTransformers embeddings, unless later moved to cloud.
- RAG retrieval and prompt construction.

What runs in the cloud:

- The Qwen model and adapter, served by vLLM/TGI/RunPod/Hugging Face in an HTTP endpoint.
- Prefer an OpenAI-compatible `/v1/chat/completions` endpoint because it keeps the Flask code simple and provider-portable.

How the backend talks to the cloud model:

- `ModelRouter` should select a backend based on `MODEL_BACKEND`.
- In `MODEL_BACKEND=remote`, route task prompts to `RemoteModel.generate`.
- `RemoteModel` should send HTTP requests with timeout and optional `Authorization: Bearer ...`.
- Existing controllers should continue calling `paper_analyzer.model_router.summarize(...)`, `answer_question(...)`, and other task methods.

Needed environment variables:

- Existing: `MONGO_URI`, `STORAGE_PATH`, `BASE_MODEL_NAME`, `ADAPTER_PATH`, `USE_HUGGINGFACE_REPO`, `HUGGINGFACE_TOKEN`.
- New: `MODEL_BACKEND=local|remote|mock`, `MODEL_API_URL`, `MODEL_API_TOKEN`, `MODEL_API_FORMAT=openai|huggingface|runpod`, `MODEL_TIMEOUT_SECONDS`, `ALLOW_CPU_MODEL=false`.

Fallback/mock mode:

- `MODEL_BACKEND=mock` should avoid loading any local LLM.
- Mock responses should be deterministic and clearly marked as demo/mock internally, while keeping response schemas unchanged.
- Mock mode should allow `/health`, upload, Q&A, summary, and flowchart routes to be demonstrated without a cloud endpoint.

How to test:

- Start MongoDB.
- Start backend in `MODEL_BACKEND=mock` first and verify `/health`.
- Upload a small PDF and verify MongoDB/storage flow.
- Test Q&A, summary, and flowchart in mock mode.
- Switch to `MODEL_BACKEND=remote`, configure the endpoint, and repeat.
- Keep `MODEL_BACKEND=local` for the existing GPU laptop path.

## 12. Minimal Migration Plan

Do not implement yet. Safe step-by-step plan:

1. Add model backend configuration in `backend/app/config.py`.
   - Add `MODEL_BACKEND`, `MODEL_API_URL`, `MODEL_API_TOKEN`, `MODEL_API_FORMAT`, `MODEL_TIMEOUT_SECONDS`, and `ALLOW_CPU_MODEL`.
   - Keep existing local model variables.

2. Refactor model loading to avoid unconditional local model load.
   - Change `backend/app/models/model_router.py` so it selects local, remote, or mock based on config.
   - In remote/mock mode, do not instantiate `LocalModel`.
   - Preserve current local GPU behavior when `MODEL_BACKEND=local`.

3. Create `backend/app/models/remote_model.py`.
   - Use `requests` because it is already in `backend/requirements.txt`.
   - Support OpenAI-compatible `/v1/chat/completions`.
   - Add adapter methods or format selection for Hugging Face/TGI and RunPod if needed.
   - Include timeout handling and clean errors.
   - Never print tokens.

4. Create `backend/app/models/mock_model.py`.
   - Return deterministic demo responses for `generate`.
   - Optionally return parseable JSON for metadata and keyword relationship prompts.
   - Keep schemas compatible with existing parsers.

5. Keep prompt building centralized.
   - Leave `PromptTemplates` in place.
   - Remote client can send either the rendered prompt as user content or parse ChatML into messages later.
   - Minimal safe version sends the existing prompt as a single user message to the remote endpoint.

6. Preserve existing routes.
   - Keep `/health`, `/api/upload`, `/api/qa/<paper_id>`, `/api/summarize/<paper_id>`, `/api/flowchart/<paper_id>` unchanged.
   - Controllers should not need provider-specific logic.

7. Add request timeout handling.
   - `RemoteModel.generate` should use `timeout=MODEL_TIMEOUT_SECONDS`.
   - Return a clear controlled exception or error object if the endpoint times out.
   - Controllers can continue returning JSON errors, but messages should identify remote inference timeout without exposing URL tokens.

8. Improve `/health`.
   - Show selected model backend.
   - Show whether local model is loaded.
   - Show whether remote URL is configured as true/false, not the full secret-bearing URL.
   - Show MongoDB status if possible with a short ping timeout.
   - Never expose tokens.

9. Storage safety cleanup.
   - Recommend absolute `STORAGE_PATH`.
   - Keep directory creation in `PDFProcessor`.
   - Keep Docker volume mounted to `/app/storage`.

10. Docker update for remote mode.
   - Add new env vars to `.env` and compose pass-through.
   - Reduce backend gunicorn workers for local model mode or document `workers=1` for local GPU mode.
   - Fix nginx proxy/backend internal port mismatch if frontend starts using API.

11. Test `/health`.
   - Start in mock mode first.
   - Verify backend starts without downloading/loading Qwen.
   - Verify health does not expose secrets.

12. Test upload, summarize, Q&A, and flowchart.
   - Use a tiny sample PDF.
   - Test mock mode first.
   - Test remote mode after cloud endpoint is warm.
   - Test local mode only on GPU laptop.

## 13. Exact Code Change Targets

| File/function | Current role | Why it needs to change | Recommended change | Risk level |
| --- | --- | --- | --- | --- |
| `backend/app/config.py::Config.__init__` | Loads runtime env vars. | No model backend selection or remote endpoint settings exist. | Add model backend and timeout settings; optionally wire existing RAG env vars later. | Low |
| `backend/app/models/model_router.py::ModelRouter.__init__` | Always creates `LocalModel`. | Causes local LLM load even when remote mode is desired. | Select local, remote, or mock backend based on config. | High |
| `backend/app/models/model_router.py` task methods | Build prompts and call `self.model.generate`. | These methods can remain but must work with any backend implementing `generate`. | Keep public methods stable; route generation to selected backend. | Medium |
| `backend/app/models/local_model.py::LocalModel.__init__` | Loads model immediately. | Local mode should be preserved but gated. CPU behavior should be explicit. | Keep local load path; add optional CPU guard using `ALLOW_CPU_MODEL`; do not instantiate outside local mode. | Medium |
| `backend/app/models/remote_model.py` | Does not exist. | Needed for cloud inference. | Add HTTP client with OpenAI/HF/RunPod formats, auth, timeouts, clean errors. | Medium |
| `backend/app/models/mock_model.py` | Does not exist. | Needed for no-GPU demo fallback and tests. | Add deterministic `generate` implementation. | Low |
| `backend/app/main.py::health` | Reports model config and Mongo URI details. | Should show backend status without exposing sensitive values. | Add backend mode fields, remote configured boolean, sanitized MongoDB status, no tokens. | Medium |
| `backend/app/controllers.py` module-level initialization | Constructs `PaperAnalyzer` at import time. | App startup can fail before route registration if model/Mongo/embedder load fails. | For minimal migration, remote/mock avoids local LLM; later consider lazy initialization or app factory. | High |
| `backend/app/paper_analyzer.py::PaperAnalyzer.__init__` | Constructs embedder, vector store, model router, flowchart generator. | Config values for embeddings/chunks/renderer are not fully wired. | Pass `Config` or explicit settings; avoid direct `os.getenv` duplication. | Medium |
| `backend/app/rag/embedder.py::Embedder.__init__` | Loads embedding model immediately. | CPU mode can still download/load at startup. | Optional future lazy load or health visibility; not required for LLM remote migration. | Medium |
| `backend/app/flowchart/mermaid_renderer.py::render` | Calls external `mermaid.ink`. | Flowchart route depends on external network and 30-second timeout. | Keep for now; add clearer error if external renderer fails. | Low |
| `docker-compose.yml` backend/frontend sections | Runs services and passes env vars. | Backend internal port/proxy mismatch and missing model backend envs. | Add remote env vars; fix frontend proxy to `backend:5000` or backend listen port. | Medium |
| `backend/Dockerfile` CMD | Runs 4 gunicorn workers. | Local model mode can load model 4 times. | Use fewer workers for local model mode or document separate remote/local commands. | Medium |

## 14. Storage and Permission Issues

Current storage handling:

- `Config.STORAGE_PATH` defaults to `./storage`.
- `PDFProcessor` converts relative paths to be relative to the backend directory: `backend/<storage_path>`.
- The directory is created with `mkdir(parents=True, exist_ok=True, mode=0o755)`.
- Uploaded PDFs are saved as `<paper_id>.pdf`.
- Docker sets `STORAGE_PATH=/app/storage` and mounts `./backend/storage:/app/storage`.

Risks:

- Docs mention storage permission issues and suggest `chmod 777` as a fallback. That is acceptable for emergency local debugging but not ideal.
- Relative paths can still confuse operators because local `./storage` becomes `backend/storage`, while Docker uses `/app/storage`.
- On Windows, Unix-style `chmod` instructions do not directly apply.
- Docker volume permissions may vary by host OS.

Safe final storage approach:

- Use an absolute `STORAGE_PATH` in `.env` for local demos.
- Use `/app/storage` in Docker.
- Keep automatic directory creation.
- Do not store uploaded PDFs outside the project or configured storage directory.
- Keep volume mapping explicit: `./backend/storage:/app/storage`.
- Avoid `chmod 777` in normal instructions; use ownership/ACL-specific guidance per OS.

## 15. Docker and Deployment Review

Services defined in `docker-compose.yml`:

| Service | Purpose | Ports |
| --- | --- | --- |
| `frontend` | Builds React/Vite app and serves with nginx. | Host `2600` to container `80`. |
| `backend` | Builds Flask backend container. | Host `2750` to container `5000`. |
| `mongo` | MongoDB 6.0 container. | Host `27017` to container `27017`. |

Findings:

- MongoDB is included.
- Backend is containerized.
- Frontend is containerized.
- Backend Dockerfile installs ML dependencies but does not include model weights directly.
- On startup, the backend container will attempt to download/load model artifacts unless already cached or otherwise available.
- Docker setup is unlikely to work reliably on a no-GPU laptop with current local model loading.
- Backend Dockerfile exposes and binds port `5000`; compose maps host `2750:5000`.
- Frontend nginx config proxies `/api/` to `http://backend:2750`, but inside Docker the backend service listens on `5000`. This appears inconsistent.
- Compose sets `VITE_API_URL=http://backend:2750/api`, but current frontend code does not use it.
- Compose passes `FLOWCHART_API_URL`, but backend code does not read it.
- Backend gunicorn runs 4 workers, which is risky for local LLM mode because model load may happen per worker.
- MongoDB root username/password env vars are set for the Mongo container. If those are provided, `MONGO_URI` should include credentials and `authSource=admin`.

Changes needed for remote cloud inference:

- Add model backend env vars to `.env` and compose.
- Ensure `MODEL_BACKEND=remote` prevents local model load in the backend container.
- Keep `STORAGE_PATH=/app/storage`.
- Consider reducing backend workers or documenting separate worker counts for local vs remote mode.
- Fix frontend proxy to the backend container's actual internal port if frontend API calls are added.

## 16. Final Recommendation

Best cloud option: **RunPod GPU or similar cloud GPU running a vLLM OpenAI-compatible server**, with Hugging Face Inference Endpoint as a good managed alternative if budget allows.

Best backend mode design: **`MODEL_BACKEND=local|remote|mock`** behind the existing `ModelRouter` interface.

Implement remote inference now if the goal is a no-GPU laptop demo. The current startup path is too tightly coupled to local model loading for reliable CPU-only use.

Keep local GPU mode. It preserves the current working architecture for the GPU laptop and avoids losing the fine-tuned local workflow.

Add mock mode for demos. It provides a safe fallback when the cloud endpoint is down, cold, or out of budget.

What should be done next:

1. Implement the backend selector and remote client without changing route paths.
2. Prevent local LLM loading when `MODEL_BACKEND=remote` or `MODEL_BACKEND=mock`.
3. Sanitize `/health` so it does not expose sensitive config.
4. Test mock mode first, then remote mode, then local GPU mode.
