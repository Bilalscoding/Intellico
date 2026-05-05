# Colab T4 Remote Model Guide

## 1. Purpose

This guide shows how to use Google Colab with a T4 GPU as a temporary student/demo model inference endpoint for Intellico.

Colab should run only the model inference server. Your laptop should still run:

- Flask backend
- MongoDB
- PDF storage
- PDF extraction
- Embeddings
- RAG retrieval
- Existing backend API routes

This is not production hosting. Colab free/temporary runtimes can disconnect, change URLs, lose GPU access, or stop without warning.

## 2. Architecture

```text
Laptop Flask backend
  MODEL_BACKEND=remote
        |
        | HTTP POST /v1/chat/completions
        v
Google Colab T4 FastAPI model endpoint
        |
        | generated text response
        v
Laptop Flask backend returns existing API response to frontend
```

The frontend should continue calling the same laptop backend routes:

- `POST /api/upload`
- `POST /api/qa/<paper_id>`
- `GET /api/summarize/<paper_id>`
- `GET /api/flowchart/<paper_id>`

## 3. Colab Setup Steps

### Step 1: Open Google Colab

Open Google Colab and create a new notebook.

### Step 2: Enable T4 GPU

In Colab:

```text
Runtime > Change runtime type > Hardware accelerator > T4 GPU
```

Then run:

```bash
!nvidia-smi
```

You should see a T4 GPU listed. If no GPU appears, stop and change the runtime before loading the model.

### Step 3: Install Required Packages

Run this in a Colab cell:

```bash
!pip install -q transformers accelerate peft bitsandbytes fastapi uvicorn pyngrok nest_asyncio requests huggingface_hub
```

### Step 4: Login To Hugging Face If Needed

If your base model or adapter is private, log in using a token. Do not hardcode the token in the notebook.

```python
from huggingface_hub import notebook_login

notebook_login()
```

If your adapter is public, this step may not be needed.

### Step 5: Configure Model And Adapter

Set these values in a Colab cell:

```python
BASE_MODEL_NAME = "Qwen/Qwen2.5-1.5B-Instruct"

# Set to None if you do not want to load a LoRA/PEFT adapter.
# Example: "your-username/your-dental-lora-adapter"
ADAPTER_PATH = None

# Set True when ADAPTER_PATH is a Hugging Face repo.
# Set False when ADAPTER_PATH is a local Colab path.
USE_HUGGINGFACE_REPO = True
```

### Step 6: Load Qwen And Optional PEFT/LoRA Adapter

Run this in Colab only. Do not run this on the no-GPU laptop.

```python
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_use_double_quant=True,
)

tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_NAME, trust_remote_code=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL_NAME,
    quantization_config=bnb_config,
    device_map="auto",
    trust_remote_code=True,
)

if ADAPTER_PATH:
    model = PeftModel.from_pretrained(
        model,
        ADAPTER_PATH,
        device_map="auto",
    )

model.eval()
print(f"Model loaded. Adapter loaded: {bool(ADAPTER_PATH)}")
```

### Step 7: Start A Small FastAPI Inference Server

This server exposes an OpenAI-compatible endpoint:

```text
POST /v1/chat/completions
```

The notebook file `notebooks/Intellico_Colab_T4_Remote_Model_Server.ipynb` contains the recommended server implementation. It uses `tokenizer.apply_chat_template` for Qwen when available, falls back to ChatML only if needed, treats `temperature=0` as greedy decoding, and returns `adapter_loaded` in `/health`.

Run the notebook cell by cell instead of copying this older compact snippet when possible. The endpoint remains:

```text
POST /v1/chat/completions
```

### Step 8: Create A Public Tunnel

Your laptop cannot call Colab's local `localhost:8000` directly. For a temporary demo, expose the Colab server with a tunnel.

Using ngrok:

```python
from pyngrok import ngrok

# If your ngrok account requires an auth token, set it securely.
# Do not hardcode or print the token.
# ngrok.set_auth_token("paste-token-here")

public_url = ngrok.connect(8000, "http")
print(public_url)
```

Copy the public URL printed by ngrok. It should look similar to:

```text
https://example-public-url.ngrok-free.app
```

Your laptop backend will use:

```text
https://example-public-url.ngrok-free.app/v1/chat/completions
```

## 4. Endpoint Format

Preferred endpoint:

```text
POST /v1/chat/completions
```

Request:

```json
{
  "model": "Qwen/Qwen2.5-1.5B-Instruct",
  "messages": [
    {"role": "user", "content": "prompt here"}
  ],
  "max_tokens": 512,
  "temperature": 0.7,
  "top_p": 0.9
}
```

Response:

```json
{
  "choices": [
    {
      "message": {
        "content": "generated answer here"
      }
    }
  ]
}
```

Optional direct Colab test:

```python
import requests

url = public_url.public_url + "/v1/chat/completions"
payload = {
    "model": BASE_MODEL_NAME,
    "messages": [
        {"role": "user", "content": "Summarize the purpose of dental research in one sentence."}
    ],
    "max_tokens": 80,
    "temperature": 0.3,
    "top_p": 0.9,
}

headers = {}
if API_TOKEN:
    headers["Authorization"] = f"Bearer {API_TOKEN}"

response = requests.post(url, json=payload, headers=headers, timeout=120)
print(response.status_code)
print(response.json())
```

## 5. Tunnel Warning

Colab free tier is temporary and not guaranteed.

Do not add keep-alive hacks, bypass tricks, or automation intended to evade Colab runtime limits. This setup is only for interactive student testing and live demos while you are actively using the notebook.

Expect:

- Runtime disconnects.
- GPU unavailability.
- Tunnel URL changes.
- Cold startup time when loading the model.
- Occasional tunnel/network failures.

## 6. Laptop Backend `.env` Example

On your laptop, configure the Flask backend to call the Colab endpoint:

```env
MODEL_BACKEND=remote
MODEL_API_FORMAT=openai
MODEL_API_URL=<paste_colab_public_url_here>/v1/chat/completions
MODEL_API_TOKEN=
MODEL_API_MODEL=Qwen/Qwen2.5-1.5B-Instruct
MODEL_TIMEOUT_SECONDS=120
ALLOW_CPU_MODEL=false
RAG_DEBUG=false
```

If you enabled `API_TOKEN` in the Colab server, set the same value in `MODEL_API_TOKEN`. Keep it in `.env`; do not commit it.

Existing backend values still matter:

```env
MONGO_URI=mongodb://localhost:27018/
STORAGE_PATH=./storage
FLASK_HOST=0.0.0.0
FLASK_PORT=2750
FLASK_DEBUG=false
```

## 7. Testing Steps

### Step 1: Start MongoDB On Laptop

If using Docker with host port `27018`:

```bash
docker run -d -p 27018:27017 --name mongo mongo:6.0
```

If using default host port `27017`:

```bash
docker run -d -p 27017:27017 --name mongo mongo:6.0
```

Make sure `MONGO_URI` matches the host port you use.

### Step 2: Start Flask Backend On Laptop

```bash
cd backend
python -m app.main
```

After remote inference support is implemented, the backend should start without loading Qwen locally when:

```env
MODEL_BACKEND=remote
```

### Step 3: Test `/health`

```bash
curl http://localhost:2750/health
```

Expected behavior:

- Backend is running.
- Selected model backend is remote.
- Tokens are not shown.
- Local Qwen model is not loaded on the laptop.

### Step 4: Upload PDF

```bash
curl -X POST http://localhost:2750/api/upload \
  -F "file=@path/to/your/paper.pdf"
```

Save the returned `paper_id`.

### Step 5: Test Q&A

PowerShell JSON quoting with `curl.exe` can fail. Prefer `Invoke-RestMethod`:

```powershell
$body = @{ question = "What is the main methodology?" } | ConvertTo-Json
Invoke-RestMethod `
  -Uri "http://localhost:2750/api/qa/<paper_id>" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

For the oral health disparities paper, the answer should explain that it is a conceptual/review-style paper that develops an organizing framework, draws from epidemiology and sociology models, and applies the framework through Alaska Native and Latino case studies.

```bash
curl -X POST http://localhost:2750/api/qa/<paper_id> \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the main methodology?"}'
```

### Step 6: Test Summary

```bash
curl http://localhost:2750/api/summarize/<paper_id>
```

### Step 7: Test Flowchart

```bash
curl -o flowchart.svg http://localhost:2750/api/flowchart/<paper_id>
```

The flowchart route still depends on:

- Colab model endpoint for keyword relationship extraction.
- Mermaid rendering through `mermaid.ink`, if the current Mermaid renderer remains enabled.

## 8. Fallback Plan

If Colab disconnects during a demo:

1. Stop the laptop backend.
2. Change `.env`:

```env
MODEL_BACKEND=mock
```

3. Restart the backend:

```bash
cd backend
python -m app.main
```

4. Continue the demo with deterministic mock responses.

This fallback requires mock mode to be implemented in the backend. It should preserve the same frontend/backend API routes.

## 9. Limitations

- Colab GPU is not always available.
- Runtime can disconnect at any time.
- First model load can take time.
- Public tunnel URL changes every session.
- Tunnel providers may require account setup or auth tokens.
- Public tunnel latency can be high.
- Upload, Q&A, summary, and flowchart routes can timeout if Colab is slow.
- This is not suitable for production.
- Do not store long-term secrets in the notebook.
- Do not commit tokens, endpoint auth values, or private adapter details.
