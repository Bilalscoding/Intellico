# Colab Notebook Usage Steps

## Notebook Location

The notebook was created here:

```text
notebooks/Intellico_Colab_T4_Remote_Model_Server.ipynb
```

It runs only the Intellico remote model inference server. Your laptop still runs the Flask backend, MongoDB, storage, PDF extraction, embeddings, RAG retrieval, frontend, and existing API routes.

## Upload To Colab

1. Open Google Colab.
2. Choose `File > Upload notebook`.
3. Upload `notebooks/Intellico_Colab_T4_Remote_Model_Server.ipynb`.
4. In Colab, choose `Runtime > Change runtime type`.
5. Set `Hardware accelerator` to `T4 GPU`.
6. Run the notebook cell by cell from top to bottom.

## Run Cell By Cell

1. Verify GPU with `!nvidia-smi`.
2. Install the required packages.
3. Run Hugging Face login only if your model or adapter is private.
4. Edit the model configuration cell:
   - Keep `BASE_MODEL_NAME="Qwen/Qwen2.5-1.5B-Instruct"`.
   - Set `ADAPTER_PATH` only if you have a fine-tuned dental PEFT/LoRA adapter.
   - Leave `ADAPTER_PATH=None` or `ADAPTER_PATH=""` to use the base model only.
   - Optionally set `API_TOKEN` to protect the public endpoint.
5. Load the tokenizer and model.
6. Create and start the FastAPI server.
7. Test the local Colab endpoint.
8. Start the ngrok tunnel.
9. Copy the printed laptop `.env` values.

## Copy The ngrok URL Into The Laptop Backend

After the ngrok cell runs, the notebook prints a public URL such as:

```text
https://your-ngrok-url.ngrok-free.app
```

Use that URL in your laptop backend environment:

```env
MODEL_BACKEND=remote
MODEL_API_FORMAT=openai
MODEL_API_URL=https://your-ngrok-url.ngrok-free.app/v1/chat/completions
MODEL_API_MODEL=Qwen/Qwen2.5-1.5B-Instruct
MODEL_TIMEOUT_SECONDS=120
ALLOW_CPU_MODEL=false
```

If you set `API_TOKEN` in Colab, set this on the laptop too:

```env
MODEL_API_TOKEN=<same API_TOKEN you set in Colab>
```

Do not commit real tokens to git.

## Start The Laptop Backend

Keep the Colab notebook running. On the laptop:

```bash
cd backend
python -m app.main
```

Test:

```powershell
curl.exe http://localhost:2750/health
```

Then test PDF upload, Q&A, summary, and flowchart routes from your normal backend workflow.

## Quality Test For Q&A

PowerShell JSON quoting with `curl.exe` is easy to get wrong. Prefer `Invoke-RestMethod`:

```powershell
$body = @{ question = "What is the main methodology?" } | ConvertTo-Json
Invoke-RestMethod `
  -Uri "http://localhost:2750/api/qa/<paper_id>" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

For the oral health disparities paper, a good answer should say that the paper uses a conceptual/review-style approach, develops an organizing framework for oral health disparities, draws on epidemiology and sociology models, and applies the framework through case studies involving Alaska Native and Latino populations.

## Switch Back To Mock Mode

If Colab disconnects or the tunnel stops working, stop the laptop backend and switch to mock mode:

```powershell
$env:MODEL_BACKEND="mock"
python -m app.main
```

Or set this in `.env`:

```env
MODEL_BACKEND=mock
```

Mock mode keeps the demo running without Colab and without loading local Qwen.

## Important Reminders

- Colab is temporary student/demo infrastructure, not production hosting.
- The public tunnel URL changes every session.
- Do not add keep-alive hacks or tricks to bypass Colab limits.
- Do not hardcode Hugging Face or ngrok tokens.
- Use `API_TOKEN` if exposing the endpoint beyond your own laptop.
- The notebook server uses Qwen's chat template when available and falls back to ChatML formatting only if needed.
