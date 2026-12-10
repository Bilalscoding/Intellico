# Implementation

## Ingestion and metadata

The upload route accepts multipart field `file`, creates a UUID and saves the PDF to the configured storage directory. PyPDF2 and pdfplumber extract text and PDF metadata. Heading heuristics identify sections and the backend checks the opening text for dental scope. A background thread stores paper data and embeddings, then requests structured title, authors, abstract, keywords and publication date from the model. The model sees the opening portion of the text. Parsed metadata is stored in MongoDB and the frontend fetches it from `/api/paper/<id>`.

## Chunking, storage and retrieval

The chunker organizes overlapping word windows, preserving section and index information. BGE generates dense vectors through Sentence Transformers. PyMongo stores text and vectors in `chunks` and paper metadata in `papers`. Retrieval embeds the question, finds chunks for the requested paper and computes cosine similarity with NumPy. This implementation retrieves over stored vectors in the application process. It requires no Atlas Vector Search index. The RAG chain formats passages with section labels for the prompt.

## Inference and outputs

The model router constructs task-specific prompts and invokes the Transformers causal language model. CUDA uses NF4 quantization. CPU uses the public base model or configured base and optional local or Hugging Face PEFT adapter. Q&A retrieves paper-specific passages and sends them with the question. The summarizer generates section summaries, uses RAG to retrieve material for findings, then synthesizes the overall report. The keyword panel uses metadata keywords. A separate model prompt extracts concept relationships for diagrams.

## Flowcharts

The API rebuilds paper text from chunks, limits the prompt length, parses model-produced terms and edges and converts them into a concept diagram. The default Mermaid implementation requests SVG from Mermaid Ink. The repository can render diagrams locally through Graphviz when configured. The API returns raw SVG from cache and a base64-encoded SVG in a completion event on a cache miss.

## Guardrails

The dentistry-specific guardrail uses regular expressions with dental and unrelated domain indicators. Relevant paper context helps allow research questions about methods or results. The API applies checks at selected input and output boundaries. These heuristics are imperfect and can yield false positives or false negatives.

## Streaming and cache

New summary and flowchart requests use server-sent events. Each progress event has a stage and message. A terminal event carries the result or an error. A cached summary returns JSON and a cached flowchart returns raw SVG. Q&A returns JSON and caches normalized question hashes per paper. MongoDB collections `summaries`, `flowcharts` and `qa_cache` store outputs and access information. The service provides cache statistics and maintenance endpoints for a trusted local operator. [API reference](docs/BACKEND_OVERVIEW.md)
