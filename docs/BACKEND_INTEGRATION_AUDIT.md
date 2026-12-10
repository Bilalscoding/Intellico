# Frontend integration checklist

1. Start MongoDB and Flask, then open `/health` directly and from the browser where Next.js is loaded.
2. Verify the browser API URL and CORS behavior. Compose publishes a browser-reachable address and uses service DNS for MongoDB.
3. Upload a permitted text PDF, confirm HTTP 202 and poll its ID to readiness. Inspect the detail response for metadata and keywords. Check that invalid files and deliberately unrelated inputs get a meaningful error.
4. Open **Summary** and **Flowchart** with a new paper. Check that progress arrives before completion. Reopen both panels to exercise cached JSON and cached SVG. Change the selected paper during a request to verify the result stays associated with the original paper.
5. Ask a dental research question and repeat it. Compare cache status and verify that the answer stays grounded in the paper.
6. Verify that **Download SVG** saves an image and that **Copy** uses the detailed summary.
7. Use a missing paper ID or stop a dependency in an isolated test deployment to check error feedback. Review backend logs for failures.

[API reference](BACKEND_OVERVIEW.md) · [Observed testing](../TESTING.md)
