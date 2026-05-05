# Remote Inference Implementation Summary

## What Changed

The backend now supports three model modes:

- `MODEL_BACKEND=local`: current GPU laptop behavior using the local Qwen model.
- `MODEL_BACKEND=remote`: does not load local Qwen; sends prompts to a remote HTTP endpoint.
- `MODEL_BACKEND=mock`: does not load local Qwen; returns deterministic demo-safe responses.

The important startup fix is that `LocalModel` is imported and instantiated only when `MODEL_BACKEND=local`.

## Files Changed

| File | Change |
| --- | --- |
| `backend/app/config.py` | Added model backend, remote API, timeout, mock, and CPU guard settings. |
| `backend/app/main.py` | Loads `.env` before importing controllers and returns safe `/health` model/MongoDB status. |
| `backend/app/controllers.py` | Replaced direct route-level torch import with safe optional CUDA cache helper. |
| `backend/app/models/model_router.py` | Selects local, remote, or mock backend without importing `LocalModel` in remote/mock mode. |
| `backend/app/models/local_model.py` | Added no-GPU guard for local mode and optional CPU best-effort mode. |
| `backend/app/flowchart/keyword_relationship_extractor.py` | Avoids top-level torch import and parses valid nested JSON relationship output. |
| `docker-compose.yml` | Passes remote inference env vars to backend and fixes frontend API env target to backend container port `5000`. |
| `frontend/nginx.conf` | Fixes Docker internal API proxy target to `backend:5000`. |

## Files Created

| File | Purpose |
| --- | --- |
| `backend/app/models/mock_model.py` | Deterministic no-ML mock model backend. |
| `backend/app/models/remote_model.py` | Remote HTTP model client for OpenAI/Hugging Face style endpoints. |
| `.env.example` | Safe example environment file for mock, remote, and local modes. |
| `docs/REMOTE_INFERENCE_IMPLEMENTATION_SUMMARY.md` | This implementation/runbook summary. |

## Run Mock Mode

Use this on a no-GPU laptop when you want the backend to start without local Qwen:

```env
MODEL_BACKEND=mock
MODEL_API_FORMAT=openai
MODEL_API_URL=
MODEL_API_TOKEN=
MODEL_API_MODEL=
MODEL_TIMEOUT_SECONDS=120
ALLOW_CPU_MODEL=false
MOCK_MODEL=false
MONGO_URI=mongodb://localhost:27018/
STORAGE_PATH=./storage
```

Start the backend:

```bash
cd backend
python -m app.main
```

## Run Remote Colab Mode

Start the Colab FastAPI endpoint from `docs/COLAB_T4_REMOTE_MODEL_GUIDE.md`, copy the public tunnel URL, then configure the laptop backend:

```env
MODEL_BACKEND=remote
MODEL_API_FORMAT=openai
MODEL_API_URL=<paste_colab_public_url_here>/v1/chat/completions
MODEL_API_TOKEN=
MODEL_API_MODEL=Qwen/Qwen2.5-1.5B-Instruct
MODEL_TIMEOUT_SECONDS=120
ALLOW_CPU_MODEL=false
MONGO_URI=mongodb://localhost:27018/
STORAGE_PATH=./storage
```

If the Colab server uses an API token, put it in `MODEL_API_TOKEN` and keep it out of git.

Start the backend:

```bash
cd backend
python -m app.main
```

## Run Local GPU Mode

Use this only on a GPU-capable laptop:

```env
MODEL_BACKEND=local
BASE_MODEL_NAME=Qwen/Qwen2.5-1.5B-Instruct
ADAPTER_PATH=<optional_adapter_path_or_repo>
USE_HUGGINGFACE_REPO=false
HUGGINGFACE_TOKEN=
ALLOW_CPU_MODEL=false
```

Start the backend:

```bash
cd backend
python -m app.main
```

If no CUDA device is available, local mode now raises a clear error instead of trying to load Qwen by accident. `ALLOW_CPU_MODEL=true` is available only as slow best-effort mode.

## Health Check Test

```bash
curl http://localhost:2750/health
```

Expected safe fields:

```json
{
  "status": "ok",
  "server": "running",
  "mongodb": {
    "status": "ok"
  },
  "model": {
    "backend": "mock",
    "local_loaded": false,
    "remote_url_configured": false,
    "api_format": "openai",
    "timeout_seconds": 120
  }
}
```

Tokens and full credential-bearing MongoDB URIs are not returned.

## Upload Test

```bash
curl -X POST http://localhost:2750/api/upload \
  -F "file=@path/to/your/paper.pdf"
```

Save the returned `paper_id`.

## Q&A Test

```bash
curl -X POST http://localhost:2750/api/qa/<paper_id> \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the main methodology?"}'
```

## Summary Test

```bash
curl http://localhost:2750/api/summarize/<paper_id>
```

## Flowchart Test

```bash
curl -o flowchart.svg http://localhost:2750/api/flowchart/<paper_id>
```

In remote mode, this route uses the remote model for keyword relationships and the existing Mermaid renderer for SVG output.

## Rollback Instructions

To return to the previous GPU-local behavior:

1. Set `MODEL_BACKEND=local`.
2. Keep your previous `BASE_MODEL_NAME`, `ADAPTER_PATH`, `USE_HUGGINGFACE_REPO`, and `HUGGINGFACE_TOKEN` settings.
3. Remove or ignore `MODEL_API_URL`, `MODEL_API_TOKEN`, and `MODEL_API_FORMAT`.
4. Start the backend with:

```bash
cd backend
python -m app.main
```

## Known Limitations

- The backend still loads the embedding model locally because RAG remains on the laptop.
- First embedding-model startup can take time if the embedding model is not cached.
- Upload/Q&A/summary/flowchart still require MongoDB for paper/chunk storage.
- `MODEL_API_FORMAT=runpod` intentionally raises a controlled message unless the RunPod endpoint is OpenAI-compatible.
- Docker local mode can still be memory-heavy because gunicorn uses multiple workers.
- Colab URLs change each session and are not production-stable.
