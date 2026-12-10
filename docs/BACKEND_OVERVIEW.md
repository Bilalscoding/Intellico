# Backend API reference

| Method and path | Result |
| --- | --- |
| GET `/health` | Service and model status |
| POST `/api/upload` | Multipart `file`; accepted upload returns 202 with `paper_id`, file counts and section names |
| GET `/api/status/<paper_id>` | 202 while processing, 200 when ready, or 422 on recorded failure |
| GET `/api/paper/<paper_id>` | Metadata, filename, extraction status and processing error |
| POST `/api/qa/<paper_id>` | JSON body with `question`; response includes `answer`, `num_chunks_used` and cache status |
| GET `/api/summarize/<paper_id>` | SSE on a miss, JSON on a hit; output includes summary, section summaries, findings and metadata |
| GET `/api/flowchart/<paper_id>` | SSE on a miss, raw SVG on a hit; completion includes base64 `svg` |
| GET `/api/cache/stats` | Summary, Q&A and flowchart cache metrics |
| DELETE `/api/cache/clear/<paper_id>` | Clear caches for one paper |
| DELETE `/api/cache/clear` | Clear all response caches |

SSE messages carry one JSON event in the `data:` line with a blank line after it. Event types are `progress`, `complete` and `error`. Clients should check response status and content type first. The PDF and Q&A endpoints can also return JSON validation errors. Keep this service on a trusted local network. [Implementation](../IMPLEMENTATION.md)
