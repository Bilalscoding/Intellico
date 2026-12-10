# Testing

Run checks against a disposable database and a PDF with permission for local processing. Record the Python, Node, MongoDB, model and adapter versions and distinguish a base-model run from a fine-tuned run.

## Repeatable checks

From `backend`, run `python -m compileall -q app training tests` for syntax and `python -m unittest discover -s tests` for the guardrail, streaming and summary-cache suites. Set the process environment variable `MONGO_URI` to your disposable MongoDB instance before running the suite. It creates and removes a uniquely named test database. Expect dental inputs to pass, out-of-domain inputs to be refused, progress events to precede completion, and cache access counts to increment.

With Flask running, run `python tests/test_api_integration.py --pdf path/to/approved-paper.pdf`. Expect a healthy loaded model, HTTP 202 from upload, ready status after indexing, persisted metadata, a grounded Q&A response and streamed summaries and SVG followed by cached responses. Confirm the browser can switch papers and display sections, keywords, Q&A and a downloadable SVG. Inspect output against the source paper.

Run `npm run lint`, `npx tsc --noEmit` and `npm run build` from `frontend/intellico`. Run `npm run lint` and `npm run build` from `frontend/my-app` to verify the legacy scaffold. For Docker, run `docker compose config --quiet`, then `docker compose up --build` and exercise the same live API.

## Observations during migration

| Check | Observed outcome |
| --- | --- |
| Frontend dependency installation | Lockfile installs succeeded for both original frontend snapshots. The primary Next.js package was subsequently upgraded to address dependency advisories. |
| Legacy Vite | Build passed. Lint passed after the unused imports were removed. |
| Next.js | Lint passed before the final package upgrade. Native production builds encountered a Google Fonts download failure and a Windows Turbopack worker failure. The build-time Google Fonts dependency was removed. |
| Python dependencies and syntax | Dependencies installed under Windows Python 3.13. Syntax compilation passed during migration. |
| Unit tests and MongoDB cache tests | 24 passed, including 16 guardrail checks, six cache checks using real MongoDB and two streaming checks. |
| Native Flask and model startup | The native run stopped when Windows Application Control blocked a scikit-learn extension. |
| Hugging Face adapter access | Neither historical account endpoint was accessible without credentials. Adapter initialization and quality were unverified. |
| Docker | Compose configuration passed on the migration checkout. Image builds were attempted and stopped before full verification. |
| Final runtime and end-to-end checks | Further execution was intentionally omitted. Final frontend build, browser flows, full AI inference and deployment remain unverified. |
