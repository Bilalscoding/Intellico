# Intellico Project Setup Checkpoint: Remote Colab Inference Working

## 1. Checkpoint Summary

Intellico is an AI-powered dental/research paper assistant. The backend is a Flask API that can upload PDFs, extract text, store paper chunks in MongoDB, run RAG over uploaded papers, extract metadata, answer questions, summarize papers, and generate flowchart SVGs.

This checkpoint proves the project can run on a laptop without a GPU by using:

- `MODEL_BACKEND=mock` for safe fallback/demo responses.
- `MODEL_BACKEND=remote` for real model inference through a Google Colab T4 GPU endpoint.
- `MODEL_BACKEND=local` for the original local GPU laptop behavior.

In the current working setup, the laptop runs Flask, MongoDB, PDF processing, local embeddings, RAG retrieval, and existing backend routes. Qwen runs remotely in Colab through a FastAPI OpenAI-compatible endpoint exposed by ngrok.

## 2. Current Architecture

```text
Laptop:
  - Flask backend
  - MongoDB
  - PDF upload/storage
  - PDF text extraction
  - embeddings
  - RAG retrieval
  - frontend if available

Colab:
  - Qwen/Qwen2.5-1.5B-Instruct
  - optional LoRA/PEFT adapter
  - FastAPI server
  - OpenAI-compatible endpoint
  - ngrok tunnel
```

Request flow:

```text
Frontend/laptop API request
-> Flask backend
-> RAG retrieves chunks
-> remote_model.py calls Colab endpoint
-> Colab Qwen returns answer
-> backend returns response
```

## 3. Project Modes

### MODEL_BACKEND=mock

- Does not load Qwen.
- Does not need a GPU.
- Returns deterministic demo-safe responses.
- Best fallback mode when Colab disconnects or a live model is not needed.

### MODEL_BACKEND=remote

- Does not load local Qwen.
- Calls the Colab/ngrok endpoint.
- Laptop still runs embeddings, MongoDB, PDF handling, RAG, and Flask routes.
- Best no-GPU real-model mode.

### MODEL_BACKEND=local

- Original local GPU behavior.
- Uses local Qwen and optional adapter.
- Requires a GPU unless `ALLOW_CPU_MODEL=true`.
- Not recommended for no-GPU laptops.

## 4. Prerequisites For Another Laptop

Needed:

- Windows laptop or compatible system.
- Python 3.11 recommended. The backend Dockerfile uses `python:3.11-slim`.
- Docker Desktop.
- Git if cloning or checking repository state.
- Google account for Colab.
- ngrok account/authtoken if ngrok requires authentication.
- Hugging Face account/token only if the model or adapter is private.
- This project folder copied exactly.
- Internet connection.

Docker Desktop must be installed and running before starting MongoDB through Docker.

## 5. Initial Project Folder Location

Paths may differ on another laptop. Original project root example:

```text
C:\Users\x p s\Music\Bilal\FYP\Code\Phase 1\Intellico-App\Intellico-App
```

Replace this with your own project root path everywhere below:

```text
<PROJECT_ROOT>
```

## 6. Backend Setup On Laptop

Open PowerShell.

```powershell
cd "<PROJECT_ROOT>\backend"
```

Virtual environment option A, recommended if no existing environment is active:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Virtual environment option B, if you already have a project environment:

```powershell
# Activate your existing environment instead.
```

Install backend requirements using the actual repo requirements file:

```powershell
pip install -r requirements.txt
```

Start MongoDB with Docker:

```powershell
docker run -d --name mongo -p 27018:27017 mongo:6.0
```

If the container already exists:

```powershell
docker start mongo
```

Check:

```powershell
docker ps
```

Set MongoDB URI:

```powershell
$env:MONGO_URI="mongodb://localhost:27018/"
```

## 7. Mock Mode Setup And Test

Terminal 1:

```powershell
cd "<PROJECT_ROOT>\backend"
$env:MODEL_BACKEND="mock"
$env:MONGO_URI="mongodb://localhost:27018/"
$env:ALLOW_CPU_MODEL="false"
python -m app.main
```

Terminal 2:

```powershell
curl.exe http://localhost:2750/health
```

Expected result:

- `status` is `ok`.
- `mongodb.status` is `ok`.
- model backend is `mock`.
- `local_loaded` is `false`.

Upload test PDF:

```powershell
curl.exe -X POST http://localhost:2750/api/upload -F "file=@<PROJECT_ROOT>\backend\storage\Test.pdf"
```

Copy the returned `paper_id`.

Q&A test using `Invoke-RestMethod`, not `curl.exe`:

```powershell
$paperId = "<PASTE_PAPER_ID>"
$body = @{ question = "What is the main methodology?" } | ConvertTo-Json
Invoke-RestMethod `
  -Uri "http://localhost:2750/api/qa/$paperId" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

Summary:

```powershell
curl.exe http://localhost:2750/api/summarize/<paper_id>
```

Flowchart:

```powershell
curl.exe -o flowchart_mock.svg http://localhost:2750/api/flowchart/<paper_id>
Start-Process ".\flowchart_mock.svg"
```

## 8. Colab T4 Remote Model Setup

Colab runs only the model server. It does not run the full backend.

Steps:

1. Open Google Colab.
2. Upload `notebooks/Intellico_Colab_T4_Remote_Model_Server.ipynb`.
3. Choose `Runtime > Change runtime type > T4 GPU`.
4. Run `!nvidia-smi`.
5. Run the package installation cell.
6. Run Hugging Face login only if using a private model or private adapter.
7. Model config:

```python
BASE_MODEL_NAME = "Qwen/Qwen2.5-1.5B-Instruct"
ADAPTER_PATH = None
```

Use this for base model testing:

```python
ADAPTER_PATH = None
```

Use this only if testing the adapter and it is accessible:

```python
ADAPTER_PATH = "matteeulhaq/Qwen-1.5B"
```

Set:

```python
API_TOKEN = ""
```

unless protecting the endpoint.

8. Load model.
9. Start FastAPI server.
10. Test local Colab endpoint.
11. Start ngrok.
12. Copy the public URL.
13. Final URL format:

```text
https://your-ngrok-url.ngrok-free.dev/v1/chat/completions
```

ngrok requires its own authtoken, separate from a Hugging Face token.

## 9. Remote Mode Setup On Laptop

Keep these running:

- Colab notebook.
- ngrok tunnel.
- MongoDB on laptop.

Stop the current backend with `CTRL+C`.

Terminal 1:

```powershell
cd "<PROJECT_ROOT>\backend"

$env:MODEL_BACKEND="remote"
$env:MODEL_API_FORMAT="openai"
$env:MODEL_API_URL="https://YOUR-NGROK-URL.ngrok-free.dev/v1/chat/completions"
$env:MODEL_API_MODEL="Qwen/Qwen2.5-1.5B-Instruct"
$env:MODEL_API_TOKEN=""
$env:MODEL_TIMEOUT_SECONDS="120"
$env:ALLOW_CPU_MODEL="false"
$env:MONGO_URI="mongodb://localhost:27018/"
$env:RAG_DEBUG="false"

python -m app.main
```

Health test:

```powershell
curl.exe http://localhost:2750/health
```

Expected:

- backend is `remote`.
- `local_loaded` is `false`.
- `remote_url_configured` is `true`.
- MongoDB is `ok`.

## 10. Remote Mode Route Testing

PDF upload:

```powershell
curl.exe -X POST http://localhost:2750/api/upload -F "file=@<PROJECT_ROOT>\backend\storage\Test.pdf"
```

Copy the returned `paper_id`.

Q&A using `Invoke-RestMethod`:

```powershell
$paperId = "<PASTE_PAPER_ID>"
$body = @{ question = "What is the main methodology?" } | ConvertTo-Json
Invoke-RestMethod `
  -Uri "http://localhost:2750/api/qa/$paperId" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

PowerShell `curl.exe` often breaks JSON body formatting, so `Invoke-RestMethod` is preferred for Q&A.

Summary:

```powershell
curl.exe http://localhost:2750/api/summarize/<paper_id>
```

Flowchart SVG:

```powershell
curl.exe -o flowchart_remote.svg http://localhost:2750/api/flowchart/<paper_id>
Start-Process ".\flowchart_remote.svg"
```

The `Test.pdf` path may differ on another laptop.

## 11. Direct Colab Endpoint Test

Use this PowerShell test to check whether Colab itself is working:

```powershell
$url = "https://YOUR-NGROK-URL.ngrok-free.dev/v1/chat/completions"

$payload = @{
    model = "Qwen/Qwen2.5-1.5B-Instruct"
    messages = @(
        @{
            role = "system"
            content = "You are an academic dental research assistant. Answer only from the provided context. Do not continue the source text."
        },
        @{
            role = "user"
            content = @"
Context:
This paper introduces an organizing framework for addressing oral health disparities. It presents and discusses how multiple influences on oral health and oral health disparities operate using this framework. The paper presents a conceptual framework for investigating oral health disparities, with a focus on social and cultural determinants.

Question:
What is the main methodology?

Answer in 2 sentences.
"@
        }
    )
    max_tokens = 160
    temperature = 0
    top_p = 1
} | ConvertTo-Json -Depth 10

$response = Invoke-RestMethod `
  -Uri $url `
  -Method Post `
  -ContentType "application/json" `
  -Body $payload

$response | ConvertTo-Json -Depth 10
```

Expected good answer:

```text
The paper uses a conceptual framework/review-style approach to examine oral health disparities through social and cultural determinants.
```

If direct Colab test works but backend Q&A is poor, Colab is fine and the issue is backend retrieval/context.

## 12. Environment Variables Reference

| Variable | Purpose | Example value | Mock | Remote | Local |
| --- | --- | --- | --- | --- | --- |
| `MODEL_BACKEND` | Selects model mode. | `mock`, `remote`, or `local` | Required | Required | Required |
| `MODEL_API_FORMAT` | Remote API format. | `openai` | Optional | Required | Optional |
| `MODEL_API_URL` | Remote endpoint URL. | `https://YOUR-NGROK-URL.ngrok-free.dev/v1/chat/completions` | Not used | Required | Not used |
| `MODEL_API_TOKEN` | Optional bearer token for remote endpoint. | Empty or placeholder only | Not used | Optional | Not used |
| `MODEL_API_MODEL` | Remote model name sent to endpoint. | `Qwen/Qwen2.5-1.5B-Instruct` | Optional | Recommended | Optional |
| `MODEL_TIMEOUT_SECONDS` | Remote request timeout. | `120` | Optional | Recommended | Optional |
| `ALLOW_CPU_MODEL` | Allows slow CPU local model mode. | `false` | Optional | Optional | Optional, but keep `false` unless intentional |
| `MOCK_MODEL` | Legacy/compat flag to force mock when `MODEL_BACKEND` is unset. | `false` | Optional | Optional | Optional |
| `BASE_MODEL_NAME` | Local base model name and default remote model. | `Qwen/Qwen2.5-1.5B-Instruct` | Optional | Recommended | Required |
| `ADAPTER_PATH` | Optional local/HF PEFT adapter path. | `matteeulhaq/Qwen-1.5B` or empty | Not used | Colab-side only unless local | Optional |
| `USE_HUGGINGFACE_REPO` | Treat adapter path as HF repo. | `true` or `false` | Not used | Colab/local adapter dependent | Optional |
| `HUGGINGFACE_TOKEN` | Token for private HF model/adapter. | Never commit real value | Not used | Colab/local private model only | Optional |
| `MONGO_URI` | MongoDB connection string. | `mongodb://localhost:27018/` | Required | Required | Required |
| `STORAGE_PATH` | Upload storage directory. | `./storage` | Optional | Optional | Optional |
| `FLASK_HOST` | Flask host. | `0.0.0.0` | Optional | Optional | Optional |
| `FLASK_PORT` | Flask port. | `2750` | Optional | Optional | Optional |
| `FLASK_DEBUG` | Flask debug mode. | `false` | Optional | Optional | Optional |
| `RAG_DEBUG` | Logs retrieved chunk count and short previews. | `false` | Optional | Optional, useful for Q&A debugging | Optional |
| `QA_DEBUG` | Q&A debug flag if added later. | Not present at checkpoint | Not present | Not present | Not present |

Never include real token values in docs, commits, screenshots, or chat logs.

## 13. What Has Been Verified At This Checkpoint

Verified:

- Docker MongoDB runs on port `27018`.
- Backend starts in mock mode.
- Backend starts in remote mode.
- `/health` returns `ok`.
- `local_loaded=false` in mock and remote mode.
- Upload works.
- Summary works in remote mode.
- Flowchart works in remote mode.
- Colab endpoint works directly.
- ngrok tunnel works.
- Remote mode calls Colab successfully.

## 14. Known Issues Remaining

1. Backend Q&A route still returns random fragments for some questions.
   - Direct Colab test gives clean answer.
   - Likely issue: backend RAG retrieval or context packaging.
2. Upload metadata sometimes returns `metadata.raw_response`.
   - Needs deterministic fallback/normalization.
3. Flowchart output works but labels may be rough.
4. Base Qwen is currently tested; adapter may improve domain behavior if loaded correctly.
5. Colab is temporary and not production.

## 15. Recommended Next Development Tasks

Recommended order:

1. Fix backend Q&A retrieval/context packaging.
2. Add `QA_DEBUG` logs.
3. Include abstract/introduction/framework chunks for methodology questions.
4. Add answer validation/retry fallback for Q&A.
5. Normalize metadata and remove `raw_response` from frontend response.
6. Polish flowchart labels.
7. Test optional adapter loading in Colab.
8. Add final demo script.

## 16. Troubleshooting Guide

Problem: `docker` command not found  
Fix: install and start Docker Desktop.

Problem: MongoDB connection refused on `localhost:27018`  
Fix:

```powershell
docker ps
docker start mongo
```

Or create:

```powershell
docker run -d --name mongo -p 27018:27017 mongo:6.0
```

Problem: `/health` cannot connect  
Fix: backend is not running or crashed. Check Terminal 1.

Problem: backend loads Qwen locally on no-GPU laptop  
Fix: check `MODEL_BACKEND=mock` or `MODEL_BACKEND=remote`.

Problem: ngrok authentication failed  
Fix: use ngrok authtoken, not Hugging Face token.

Problem: Hugging Face login requested  
Fix: only needed for private model/adapter.

Problem: Colab endpoint timeout  
Fix: check Colab still running, ngrok URL still active, reduce tokens, or switch to mock mode.

Problem: Q&A JSON body fails in PowerShell  
Fix: use `Invoke-RestMethod` instead of `curl.exe`.

Problem: flowchart file path with spaces fails  
Fix:

```powershell
Start-Process ".\flowchart_remote.svg"
```

## 17. Quick Demo Script

Short demo sequence:

1. Show `/health` in remote mode.
2. Upload PDF.
3. Show summary.
4. Show flowchart SVG.
5. Mention Q&A is under retrieval quality improvement if still not fixed.
6. Show mock fallback.

Mock fallback:

```powershell
CTRL+C
$env:MODEL_BACKEND="mock"
python -m app.main
```

## 18. Codex Continuation Context

### Paste this into Codex on another laptop to continue from this checkpoint

```text
Project name: Intellico.

Current architecture:
Intellico is a Flask-based AI dental/research paper assistant. The laptop backend handles Flask routes, MongoDB, PDF upload/storage, PDF text extraction, local embeddings with BAAI/bge-small-en-v1.5, RAG retrieval, metadata extraction, summarization, Q&A, and flowchart generation. The LLM can run in three modes.

Model modes:
- MODEL_BACKEND=mock: no Qwen loading, no GPU needed, deterministic demo responses.
- MODEL_BACKEND=remote: no local Qwen loading, calls a Google Colab T4 FastAPI OpenAI-compatible endpoint exposed through ngrok.
- MODEL_BACKEND=local: original local GPU behavior using Qwen/Qwen2.5-1.5B-Instruct and optional PEFT/LoRA adapter.

Remote Colab setup:
Use notebooks/Intellico_Colab_T4_Remote_Model_Server.ipynb in Google Colab. Select T4 GPU, run nvidia-smi, install packages, optionally Hugging Face login if using a private model/adapter, set BASE_MODEL_NAME="Qwen/Qwen2.5-1.5B-Instruct", set ADAPTER_PATH=None for base model or ADAPTER_PATH="matteeulhaq/Qwen-1.5B" if adapter is accessible, load the model, start FastAPI, start ngrok, and copy the public URL ending with /v1/chat/completions.

Start MongoDB:
docker run -d --name mongo -p 27018:27017 mongo:6.0
If it already exists:
docker start mongo

Start mock mode:
cd "<PROJECT_ROOT>\backend"
$env:MODEL_BACKEND="mock"
$env:MONGO_URI="mongodb://localhost:27018/"
$env:ALLOW_CPU_MODEL="false"
python -m app.main

Start remote mode:
cd "<PROJECT_ROOT>\backend"
$env:MODEL_BACKEND="remote"
$env:MODEL_API_FORMAT="openai"
$env:MODEL_API_URL="https://YOUR-NGROK-URL.ngrok-free.dev/v1/chat/completions"
$env:MODEL_API_MODEL="Qwen/Qwen2.5-1.5B-Instruct"
$env:MODEL_API_TOKEN=""
$env:MODEL_TIMEOUT_SECONDS="120"
$env:ALLOW_CPU_MODEL="false"
$env:MONGO_URI="mongodb://localhost:27018/"
$env:RAG_DEBUG="false"
python -m app.main

Current working features:
- Docker MongoDB on port 27018 works.
- Backend starts in mock mode and remote mode.
- /health works.
- local_loaded=false in mock/remote.
- PDF upload works.
- Summary works in remote mode.
- Flowchart works in remote mode and creates SVG.
- Colab endpoint works directly.
- ngrok tunnel works.
- Remote mode calls Colab successfully.

Known issues:
- Backend Q&A route technically works but can return random fragments for some questions. Direct Colab prompt test gives a clean answer, so likely issue is backend retrieval/context packaging.
- Upload metadata sometimes returns metadata.raw_response with random paper text instead of normalized fields.
- Flowchart works but labels may need polishing.
- Base Qwen has mostly been tested; optional adapter loading may improve domain behavior if configured correctly.

Recommended next fix:
Focus on backend Q&A retrieval/context packaging. Add QA_DEBUG logs, inspect retrieved chunks, ensure abstract/introduction/framework chunks are included for methodology questions, then add answer validation/retry fallback.
```

## 19. Final Checklist For Another Laptop

- [ ] Project files copied.
- [ ] Docker Desktop installed and running.
- [ ] MongoDB container running.
- [ ] Python dependencies installed.
- [ ] Backend starts in mock mode.
- [ ] `/health` works.
- [ ] Test PDF exists.
- [ ] Colab notebook uploaded.
- [ ] T4 GPU selected.
- [ ] Model loaded.
- [ ] ngrok URL copied.
- [ ] Backend starts in remote mode.
- [ ] Upload tested.
- [ ] Summary tested.
- [ ] Flowchart tested.
- [ ] Mock fallback tested.
