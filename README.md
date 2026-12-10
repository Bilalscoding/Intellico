# Intellico — AI-Powered Dental Research Paper Assistant

Intellico helps students and researchers navigate text-based dental research papers. It indexes an uploaded PDF, then uses a small language model and paper-specific retrieval to help readers find methods, outcomes and terminology.

## Current capstone team

- Muhammad Bilal Khan
- Paris
- Nehemiah Williams

## Problem and solution

Manual review of lengthy research papers makes it difficult to locate evidence and compare sections. Intellico gives the reader one workspace for generated metadata, short and detailed summaries, section summaries, paper-grounded Q&A, keywords and concept flowcharts. Dental-domain checks filter input and generated responses. Treat generated outputs as reading aids and verify them against the original paper.

## Architecture and stack

A Next.js App Router frontend uses React, TypeScript, Tailwind CSS and Zustand. Flask coordinates PDF extraction, sentence-transformer embeddings, similarity search in MongoDB and Qwen inference through PyTorch, Transformers and optional PEFT adapters. The API streams progress for new summaries and flowcharts. MongoDB retains parsed paper records, vectors and cached outputs. Uploaded files stay in the backend storage directory. [Architecture](ARCHITECTURE.md) · [Implementation](IMPLEMENTATION.md)

| Location | Contents |
| --- | --- |
| `frontend/intellico/` | Primary Next.js application and lockfile |
| `frontend/my-app/` | Preserved legacy Vite scaffold |
| `backend/app/` | Flask API, PDF extraction, inference, retrieval, guardrails and rendering |
| `backend/tests/`, `backend/training/` | Unit and integration checks, QLoRA training and evaluation |
| `docs/` | Product scope and API integration reference |
| `docker-compose.yml` | Local Next.js, Flask and MongoDB services |

## Requirements

Use Python 3.11 for parity with the backend container, Node.js 22 with npm, and MongoDB 8 for Compose parity. Native MongoDB uses TCP 27017 by default. Reserve several gigabytes of disk space for packages, models and uploads. A CUDA-capable NVIDIA GPU with compatible PyTorch and bitsandbytes improves inference speed. CPU inference uses unquantized weights and can take several minutes. An initial setup needs internet access to package registries and Hugging Face. The Mermaid renderer uses Mermaid Ink.

## Run locally

1. Start a local MongoDB instance and copy `.env.example` to `.env` at the repository root. Set `MONGO_URI` for your database. The app uses database `intellico`.
2. Create a Python virtual environment in `backend`, install `requirements.txt`, and run `python -m app.main` from `backend`. Open the health endpoint at `http://127.0.0.1:2750/health` after startup. [Quick start](QUICK_START_BACKEND.md)
3. From `frontend/intellico`, run `npm ci` and `npm run dev -- --port 2600`. Open `http://localhost:2600`. If the backend sits elsewhere, set a browser-reachable `NEXT_PUBLIC_API_BASE_URL` in `frontend/intellico/.env.local` and restart or rebuild.
4. Select **New Upload** and upload a research PDF with selectable text. [User guide](USER_GUIDE.md)

The public base model and embedder default to `Qwen/Qwen2.5-1.5B-Instruct` and `BAAI/bge-small-en-v1.5`. For trained behavior, set `ADAPTER_PATH` to an authorized local adapter or Hub repository, `USE_HUGGINGFACE_REPO=true` for a Hub adapter, and a private read token when required. [Backend configuration](BACKEND_SETUP_GUIDE.md)

## Run with Docker

Copy `.env.example` to `.env`, then run `docker compose config --quiet` and `docker compose up --build` from the repository root. The browser uses port 2600 and the backend is published on loopback port 2750. Compose resolves MongoDB at `mongo:27017` on the private project network. MongoDB data and downloaded model assets persist in named volumes. For a local adapter in Docker, mount its directory read-only in the backend container and set `ADAPTER_PATH` to the container path.

## Testing and troubleshooting

Run `npm run lint`, `npx tsc --noEmit` and `npm run build` from the Next.js directory. Execute the independent guardrail, MongoDB cache and live API checks from `backend` as documented. [Testing](TESTING.md) · [Troubleshooting](TROUBLESHOOTING.md)

## Limitations and future work

Scanned PDFs require OCR before upload. Complex layouts and unusual section headings can reduce extraction quality. The model works with truncated prompts and retrieved passages, so generated responses may miss details. History is tied to browser storage. The API assumes a trusted local environment and exposes no user accounts or access controls. Future work includes OCR, source citations in the UI, persistent user libraries, background-job durability and model quality evaluation across dental subfields.

## Provenance and dependencies

The implementation baseline is [Matteeulhaq/Intellico-App at 138c314](https://github.com/Matteeulhaq/Intellico-App/tree/138c31476579a335d40520f6adc11a805fa7ee1c). Git retains prior destination history and records the migration. Third-party dependencies and model artifacts retain their own licenses. [Qwen model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) · [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5) · [Documentation inventory](docs/DOCUMENTATION_INVENTORY.md)
