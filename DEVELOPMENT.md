# Development

Use Python 3.11, Node.js 22, npm and a disposable MongoDB instance. Follow the native startup steps and keep `.env` outside version control. Both frontend directories have their own package and lock files. Run `npm ci` in the directory you are testing. The application frontend is `frontend/intellico`.

## Code organization

- `frontend/intellico/src/app` defines the page and global styles. `src/components` implements the workspace. `src/lib/api.ts` handles the Flask API and SSE response formats. `src/lib/store.ts` persists the paper list in browser storage.
- `backend/app/main.py` loads environment settings and registers Flask routes. `controllers.py` owns HTTP handling. `paper_analyzer.py` composes PDF analysis, retrieval and inference. `models` contains templates, routing and local inference.
- `backend/app/rag/vector_store.py` owns PyMongo persistence and NumPy similarity. Review actual queries and indexes there before changing descriptive schema files.
- `backend/training` contains independent training and evaluation scripts. Use a separate environment when changing its dependency stack.

Read the protocol before editing any client/server contract. Summary and flowchart clients support a streamed first response and immediate cached formats. Per-paper work must preserve the same identifier across local files, MongoDB and browser history. [API reference](docs/BACKEND_OVERVIEW.md)

## Build and test

Run `npm run lint`, `npm run build` and `npx tsc --noEmit` in the Next.js directory. In the backend use `python -m compileall -q app training tests`, the guardrail suite and the MongoDB cache suite. Run the live HTTP script with a permission-cleared test PDF. Verify a cold and warm request for both summary and flowchart. Record the model ID and whether an adapter was loaded for model quality checks. [Testing](TESTING.md)
