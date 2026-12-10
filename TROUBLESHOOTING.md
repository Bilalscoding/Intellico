# Troubleshooting

| Symptom | Check and recovery |
| --- | --- |
| Wrong Python or failed native wheel install | Check `python --version` and `python -m pip --version` inside the environment. Recreate the virtual environment with a supported interpreter and inspect the first pip failure. |
| Node or npm command fails | Run `node --version` and use Node.js 22. Run `npm ci` inside `frontend/intellico`. In PowerShell use `npm.cmd` if script policy blocks the npm wrapper. |
| MongoDB timeout or auth error | Confirm the service is listening and check `MONGO_URI`, or `COMPOSE_MONGO_URI` inside Compose. In native use, test the same host with `mongosh` or PyMongo. With authentication, verify the auth database and application privileges. |
| Model or adapter reports 401, 403 or 404 | Confirm the exact repository ID, your read permission and any license acceptance. For a local adapter, verify the path relative to the backend process or use an absolute path. |
| Slow inference or CUDA error | Check CUDA with the application Python interpreter. Close other GPU workloads or allow extra time and RAM for CPU inference. Do not assume that the installed PyTorch package includes CUDA support. |
| Docker connection or build error | Confirm the Docker engine is running with `docker info`, validate the configuration with `docker compose config --quiet`, and inspect `docker compose logs backend`. Image builds need registry and package access, disk space and enough Docker memory. |
| Frontend opens but API requests fail | Open the backend health endpoint directly. Use a browser-reachable `NEXT_PUBLIC_API_BASE_URL`, then restart development or rebuild production. Compose service names resolve inside the network only. |
| Port in use | Change the native frontend port or Flask port as needed. Keep the frontend API URL aligned with the backend. |
| Upload or processing error | Verify the PDF has text, check dental scope, look at backend logs and check MongoDB and storage. [Storage permissions](FIX_STORAGE_PERMISSIONS.md) |
| Summary or flowchart remains pending | Check the backend logs and request status. An uncached flowchart also requires access to Mermaid Ink when using Mermaid. A reverse proxy must allow the SSE response to flush and remain open. |

Avoid pasting private URIs, tokens, papers or model output into public logs when asking for help.
