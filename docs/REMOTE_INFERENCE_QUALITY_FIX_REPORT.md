# Remote Inference Quality Fix Report

## What Was Wrong

Remote Q&A was technically working, but output quality was unstable because:

- Q&A used sampling settings (`temperature=0.7`) that encouraged random fragments.
- The Q&A prompt did not strongly prevent source-text continuation.
- The Colab server manually wrapped prompts in ChatML even though the backend prompt already used Qwen-style control tokens.
- Metadata and keyword extraction prompts allowed extra commentary around JSON.
- There was no lightweight retrieval debug mode to inspect whether RAG was returning useful chunks.

The Colab notebook also ran with the base model only unless `ADAPTER_PATH` was configured. That is valid, but the notebook needed clearer adapter instructions and health visibility.

## Files Changed

| File | Fix |
| --- | --- |
| `backend/app/config.py` | Added `RAG_DEBUG` boolean config. |
| `backend/app/models/prompt_templates.py` | Strengthened Q&A grounding, JSON-only metadata/flowchart prompts, and summary instructions. |
| `backend/app/models/model_router.py` | Added task-specific generation settings: deterministic Q&A/metadata, low-temperature summary and flowchart extraction. |
| `backend/app/models/remote_model.py` | Converts ChatML prompts to OpenAI messages, avoids Hugging Face sampling params during greedy decoding, and strips echoed prompts/control tokens. |
| `backend/app/paper_analyzer.py` | Uses configured `TOP_K_CHUNKS`, adds small methodology query expansion, and logs safe chunk previews when `RAG_DEBUG=true`. |
| `notebooks/Intellico_Colab_T4_Remote_Model_Server.ipynb` | Uses `tokenizer.apply_chat_template` when available, supports greedy decoding for `temperature=0`, adds repetition penalty, improves cleanup, and reports adapter status. |
| `docs/COLAB_NOTEBOOK_USAGE_STEPS.md` | Added adapter clarity and PowerShell Q&A quality test. |
| `docs/COLAB_T4_REMOTE_MODEL_GUIDE.md` | Updated Colab guidance, adapter notes, and Q&A test instructions. |
| `.env.example` | Added `RAG_DEBUG=false`. |

## What Was Fixed

### Q&A Grounding

The Q&A prompt now tells the model to:

- Answer only from retrieved paper context.
- Directly answer the user question.
- Avoid random source-text continuation.
- Say the paper does not clearly state the answer when context is insufficient.
- Keep answers concise and academic.
- Avoid inventing page numbers or citations.

### Remote Generation Settings

Q&A now uses:

- `temperature=0.0`
- `top_p=1.0`
- `do_sample=False`
- `max_new_tokens=320`

Metadata extraction now uses deterministic JSON-oriented settings.

Summarization and flowchart keyword extraction use lower temperatures and shorter generation limits.

### Colab Server Behavior

The notebook server now:

- Uses Qwen `tokenizer.apply_chat_template` when supported.
- Falls back to manual ChatML only when the tokenizer cannot apply a chat template.
- Treats `temperature=0` as greedy decoding and does not pass sampling-only parameters.
- Uses `repetition_penalty=1.05`.
- Cleans ChatML/control tokens without deleting normal answer text.
- Shows `adapter_loaded` and `adapter_configured` in `/health`.

The backend remote client also converts existing ChatML prompts into OpenAI-style `system`/`user`/`assistant` messages before sending them to the remote endpoint. This avoids wrapping ChatML inside another chat template on Colab.

### Safe Debugging

Set this on the laptop backend only when debugging retrieval:

```env
RAG_DEBUG=true
```

It prints:

- Number of retrieved chunks.
- Section names.
- Short previews of each chunk.

It does not print tokens, ngrok values, full papers, or environment secrets.

## How To Test

### 1. Start Colab Endpoint

Run:

```text
notebooks/Intellico_Colab_T4_Remote_Model_Server.ipynb
```

Use T4 GPU, load the model, start FastAPI, start ngrok, and copy the generated URL.

### 2. Configure Laptop Backend

```env
MODEL_BACKEND=remote
MODEL_API_FORMAT=openai
MODEL_API_URL=<colab_public_url>/v1/chat/completions
MODEL_API_MODEL=Qwen/Qwen2.5-1.5B-Instruct
MODEL_TIMEOUT_SECONDS=120
ALLOW_CPU_MODEL=false
RAG_DEBUG=false
```

### 3. Start Backend

```bash
cd backend
python -m app.main
```

### 4. Health Check

```powershell
curl.exe http://localhost:2750/health
```

Expected:

- `backend` is `remote`
- `local_loaded` is `false`
- `remote_url_configured` is `true`

### 5. Q&A Quality Test

PowerShell `curl.exe` JSON quoting can fail, so prefer `Invoke-RestMethod`:

```powershell
$body = @{ question = "What is the main methodology?" } | ConvertTo-Json
Invoke-RestMethod `
  -Uri "http://localhost:2750/api/qa/<paper_id>" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

For the paper `Reducing Oral Health Disparities: A Focus on Social and Cultural Determinants`, the answer should behave like:

```text
The paper uses a conceptual framework/review approach. It develops an organizing framework for oral health disparities using social and cultural determinants, draws from epidemiology and sociology models, and applies the framework through two case studies involving Alaska Native and Latino populations.
```

The exact wording can vary, but it should not continue random paper text or invent unsupported details.

## Remaining Limitations

- If retrieval misses the right chunks, the model still cannot answer well. Use `RAG_DEBUG=true` to inspect retrieved chunk previews.
- The base Qwen model may still be weaker than a fine-tuned dental adapter. Configure `ADAPTER_PATH` in Colab if the PEFT/LoRA adapter is available.
- Colab free GPU availability and ngrok tunnel stability are not guaranteed.
- The laptop still loads the embedding model locally for RAG.
- Flowchart generation still depends on model JSON quality and Mermaid rendering.
