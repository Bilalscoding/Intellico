# Codex Implementation Plan For Remote Inference

## Goal

Make the backend run on a laptop without a GPU by sending model prompts to a cloud inference endpoint, while keeping the existing API routes unchanged.

## Proposed Environment Variables

Reuse existing local-mode variables:

| Variable | Purpose |
| --- | --- |
| `BASE_MODEL_NAME` | Local base model name for `MODEL_BACKEND=local`. |
| `ADAPTER_PATH` | Local path or Hugging Face repo ID for local adapter loading. |
| `USE_HUGGINGFACE_REPO` | Whether `ADAPTER_PATH` is a Hugging Face repo ID. |
| `HUGGINGFACE_TOKEN` | Token for private Hugging Face local-mode model/adapter loading. |
| `MONGO_URI` | MongoDB connection string. |
| `STORAGE_PATH` | Upload storage directory. |
| `FLASK_HOST` | Flask development host. |
| `FLASK_PORT` | Flask development port. |
| `FLASK_DEBUG` | Flask debug flag. |

Add new remote/mock variables:

| Variable | Recommended default | Purpose |
| --- | --- | --- |
| `MODEL_BACKEND` | `local` | Selects `local`, `remote`, or `mock`. |
| `MODEL_API_URL` | Empty | Remote inference endpoint URL. |
| `MODEL_API_TOKEN` | Empty | Remote inference bearer token or provider token. |
| `MODEL_API_FORMAT` | `openai` | Request/response format: `openai`, `huggingface`, or `runpod`. |
| `MODEL_TIMEOUT_SECONDS` | `120` | HTTP timeout for remote model calls. |
| `ALLOW_CPU_MODEL` | `false` | Allows explicit CPU local model mode only when intentionally enabled. |
| `MOCK_MODEL` | `false` | Optional compatibility flag; prefer `MODEL_BACKEND=mock` to avoid duplicate behavior. |

No existing model API variables were confirmed from code scan. `FLOWCHART_API_URL` exists in Docker compose but is not read by backend code and should not be reused for LLM inference.

## Proposed Code Design

Recommended design:

- `backend/app/models/model_router.py` chooses between local, remote, and mock model backends.
- `backend/app/models/local_model.py` keeps current GPU/local model logic.
- `backend/app/models/remote_model.py` sends HTTP requests to the cloud endpoint.
- `backend/app/models/mock_model.py` returns deterministic demo responses.
- `backend/app/config.py` loads all model settings.
- `backend/app/controllers.py` stays mostly unchanged.
- `backend/app/models/prompt_templates.py` remains the single place for prompt construction.

Minimal interface:

```python
class AnyModelBackend:
    def generate(self, prompt: str, max_new_tokens: int, temperature: float, top_p: float = 0.9, do_sample: bool = True) -> str:
        ...
```

`ModelRouter` should keep these existing task methods stable:

- `answer_question(question, context=None)`
- `summarize(text)`
- `extract_metadata(text)`
- `extract_methodology(text)`
- `extract_keyword_relationships(text)`

This keeps the controller and frontend API paths unchanged.

## Remote Model Client Requirements

The remote model client should:

- Use `requests`, which is already present in `backend/requirements.txt`, unless there is a strong reason to add `httpx`.
- Send `Authorization: Bearer <MODEL_API_TOKEN>` only if `MODEL_API_TOKEN` exists.
- Never log or return token values.
- Support OpenAI-compatible `/v1/chat/completions` format.
- Support Hugging Face/TGI style format if needed.
- Support RunPod format if needed.
- Use `MODEL_TIMEOUT_SECONDS` for every request.
- Return clean, short errors for connection failure, timeout, HTTP errors, malformed JSON, and missing generated text.
- Never crash the whole Flask app if the remote model is down.
- Keep response text extraction centralized so providers do not leak into controllers.

OpenAI-compatible request shape:

```json
{
  "model": "configured-or-default-model-name",
  "messages": [
    {"role": "user", "content": "rendered prompt"}
  ],
  "max_tokens": 512,
  "temperature": 0.7,
  "top_p": 0.9
}
```

Hugging Face/TGI style request shape:

```json
{
  "inputs": "rendered prompt",
  "parameters": {
    "max_new_tokens": 512,
    "temperature": 0.7,
    "top_p": 0.9
  }
}
```

RunPod shape should be confirmed against the chosen endpoint template before implementation. Not confirmed from code scan.

## Health Check Requirements

The `/health` endpoint should show:

- Server status.
- MongoDB status, preferably from a short `ping`.
- Selected model backend.
- Whether local model is loaded.
- Whether remote endpoint URL is configured.
- Model API format.
- Timeout setting.
- No API tokens.
- No Hugging Face token.
- No database password.

Example safe response:

```json
{
  "status": "ok",
  "server": "running",
  "mongodb": {
    "status": "ok"
  },
  "model": {
    "backend": "remote",
    "local_loaded": false,
    "remote_url_configured": true,
    "api_format": "openai",
    "timeout_seconds": 120
  }
}
```

## Testing Checklist

Commands already supported by current repository docs:

Start MongoDB with Docker:

```bash
docker run -d -p 27017:27017 --name mongo mongo:6.0
```

Or, if port `27017` is unavailable:

```bash
docker run -d -p 27018:27017 --name mongo mongo:6.0
```

Start backend in current local mode on a GPU-capable machine:

```bash
cd backend
python -m app.main
```

After implementation, start backend in local mode:

```bash
MODEL_BACKEND=local python -m app.main
```

After implementation, start backend in remote mode:

```bash
MODEL_BACKEND=remote MODEL_API_FORMAT=openai MODEL_API_URL=https://your-endpoint.example/v1/chat/completions python -m app.main
```

After implementation, start backend in mock mode:

```bash
MODEL_BACKEND=mock python -m app.main
```

PowerShell equivalents after implementation:

```powershell
$env:MODEL_BACKEND="mock"
python -m app.main
```

Test `/health`:

```bash
curl http://localhost:2750/health
```

Test PDF upload:

```bash
curl -X POST http://localhost:2750/api/upload \
  -F "file=@path/to/your/paper.pdf"
```

Test Q&A:

```bash
curl -X POST http://localhost:2750/api/qa/<paper_id> \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the main methodology?"}'
```

Test summary:

```bash
curl http://localhost:2750/api/summarize/<paper_id>
```

Test flowchart:

```bash
curl -o flowchart.svg http://localhost:2750/api/flowchart/<paper_id>
```

Use the existing integration test script after the backend is running:

```bash
python backend/tests/test_api_integration.py --base-url http://localhost:2750 --pdf path/to/your/paper.pdf
```

## Rollback Plan

To return to current local GPU behavior:

1. Set `MODEL_BACKEND=local`.
2. Keep existing `BASE_MODEL_NAME`, `ADAPTER_PATH`, `USE_HUGGINGFACE_REPO`, and `HUGGINGFACE_TOKEN` values.
3. Remove or ignore `MODEL_API_URL`, `MODEL_API_TOKEN`, and `MODEL_API_FORMAT`.
4. Start the backend with the current supported command:

```bash
cd backend
python -m app.main
```

If remote inference changes are isolated behind `ModelRouter`, rollback should not require changing controllers or frontend API paths.

## Safety Rules

- Do not expose secrets.
- Do not remove local model mode.
- Do not break existing routes.
- Do not change frontend API paths.
- Do not run heavy inference unless explicitly asked.
- Do not install unnecessary packages.
- Do not print real API keys, Hugging Face tokens, database credentials, or private values.
- Do not load the local model when `MODEL_BACKEND=remote` or `MODEL_BACKEND=mock`.
- Do not make Docker start multiple local-model workers by accident.
