# Intellico Next.js frontend

This is the primary web interface. From this directory run `npm ci` and `npm run dev -- --port 2600`. The API defaults to `http://localhost:2750`. Set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` to change it, then restart the dev server or rebuild.

Use `npm run lint`, `npm run build` and `npx tsc --noEmit` for verification. Compose uses the standalone server output. The browser consumes both streamed and cached responses. [Project setup](../../README.md) · [API reference](../../docs/BACKEND_OVERVIEW.md)
