# Integration assumptions

- Browser paper and conversation history is stored locally. MongoDB keeps submitted papers and generated outputs. Paper IDs link both.
- Metadata can arrive after the upload response. Use the paper detail endpoint after readiness to display keywords and title.
- Summary lengths are UI views of the same generated overview. Section summaries have their own entries in the response.
- The local API base defaults to `http://localhost:2750`. Use a browser-reachable hostname when configuring the frontend.
- The service expects PDFs with extractable text and uses heading heuristics and domain checks.
