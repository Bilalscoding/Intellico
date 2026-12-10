# Backend setup

Create an isolated Python environment and install `backend/requirements.txt`. Python 3.11 matches the container. Use an installation of PyTorch compatible with your operating system and CUDA if GPU acceleration is required. Verify the selected interpreter with `python --version` and run `python -c "import torch; print(torch.cuda.is_available())"`.

## Configuration

Copy the root `.env.example`. The backend reads the root file first, falls back to `backend/.env`, and gives the process environment precedence. Start the native backend from `backend` so relative storage and adapter paths resolve predictably.

| Variable | Purpose |
| --- | --- |
| `MONGO_URI` | Native MongoDB URI. Supply credentials through the private environment when required. The application uses the `intellico` database. |
| `COMPOSE_MONGO_URI` | Compose-only override. Its default uses service DNS `mongo` and port 27017. |
| `STORAGE_PATH` | Writable upload directory. Native default `./storage`. Compose mounts `backend/storage`. |
| `BASE_MODEL_NAME` | Hub ID or local Transformers model directory. Default `Qwen/Qwen2.5-1.5B-Instruct`. |
| `ADAPTER_PATH` | Optional local PEFT adapter directory or authorized Hub repository ID. |
| `USE_HUGGINGFACE_REPO` | Set true when the adapter is a Hub ID. |
| `HUGGINGFACE_TOKEN` | Optional read token for private artifacts. Keep it in the process environment or private dotenv file. |
| `EMBEDDING_MODEL` | Sentence Transformers model. Keep the same value for indexing and querying. Re-index stored papers before changing the model. |
| `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K_CHUNKS` | Index and retrieval controls. Defaults are 512 words, 50 overlap and five results for ordinary Q&A. |
| `FLOWCHART_RENDERER` | `mermaid` or `graphviz` for concept diagram rendering. Graphviz uses a local executable. |
| `GUARDRAIL_STRICT_MODE` | Enables strict dental-domain keyword checks, default true. |
| `CORS_ORIGINS` | Comma-separated browser origins. Default allows the local UI on port 2600. |
| `FLASK_HOST`, `FLASK_PORT`, `FLASK_DEBUG` | Native binding and debug settings. Defaults are loopback, 2750 and false. |

## Model and database access

The historical source instructions cite `matteeulhaq/Qwen-1.5B` as an adapter. Ask the owner to grant read access if your evaluator will use it. Confirm its adapter configuration identifies the intended base before running. With a local adapter, use a directory containing `adapter_config.json` and adapter weights. Leave the adapter blank to verify public base-model operation. CUDA inference uses 4-bit NF4. CPU execution has a greater memory and time cost. An operator can pre-populate a private Hugging Face cache before an offline run.

For native authenticated MongoDB, set the authentication database in the URI when it differs from the application database. Grant the configured principal read/write and index creation privileges on `intellico`. Compose creates a private single MongoDB service for local evaluation. Do not expose the database or the Flask API to untrusted users.

Run `python -m app.main` from `backend` after configuring MongoDB and the model. The Flask process loads dependencies at startup, so startup time includes the first model download. [Quick start](QUICK_START_BACKEND.md) · [Troubleshooting](TROUBLESHOOTING.md)
