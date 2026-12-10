# Architecture

## System and service integration

```mermaid
flowchart LR
  Browser["Browser and local paper history"] --> Next["Next.js workspace on port 2600"]
  Browser -->|Browser API URL on port 2750| Flask["Flask API"]
  Flask --> Files["PDF storage"]
  Flask --> Mongo[("MongoDB")]
  Flask --> Models["BGE embeddings and Qwen inference"]
  Flask --> Mermaid["Mermaid Ink SVG renderer"]
```

## Frontend and backend communication

```mermaid
sequenceDiagram
  participant UI as Next.js client
  participant API as Flask
  participant DB as MongoDB
  UI->>API: POST PDF upload
  API-->>UI: 202 and paper ID
  API->>DB: Index chunks and save metadata
  UI->>API: Poll paper status
  API-->>UI: Ready
  UI->>API: Request summary or flowchart
  API->>DB: Check cached result
  alt Cache miss
    API-->>UI: Progress events and completion
  else Cache hit
    API-->>UI: Summary JSON or flowchart SVG
  end
```

## PDF processing and MongoDB data flow

```mermaid
flowchart TD
  Upload["Multipart PDF"] --> File["UUID file on disk"]
  File --> Extract["Text and headings"]
  Extract --> Guard["Dental scope check"]
  Guard --> Chunks["Overlapping section chunks"]
  Chunks --> BGE["Sentence Transformers embeddings"]
  BGE --> ChunkData[("chunks")]
  Guard --> Metadata["Model metadata extraction"]
  Metadata --> Papers[("papers")]
```

## Inference and retrieval

```mermaid
flowchart LR
  Query["Question or findings query"] --> Encode["Embed query"]
  Encode --> Similarity["NumPy cosine similarity"]
  DB[("MongoDB paper chunks")] --> Similarity
  Similarity --> Context["Top passages"]
  Context --> Prompt["Task-specific prompt"]
  Sections["Document sections"] --> Prompt
  Prompt --> Model["Qwen with optional PEFT adapter"]
  Model --> Checks["Output checks"]
  Checks --> Answer["Answer or summary"]
```

## Flowchart generation and caching

```mermaid
flowchart TD
  Request["Request analysis"] --> Cache{"MongoDB cache hit?"}
  Cache -->|Yes| Existing["Return stored output"]
  Cache -->|No| Task{"Analysis type"}
  Task -->|Flowchart| Concepts["Extract and parse terms and edges"]
  Concepts --> SVG["Render SVG"]
  Task -->|Summary or Q&A| Text["Generate and validate text"]
  SVG --> Store["Persist result and access metadata"]
  Text --> Store
  Store --> Client["Return completion"]
```
