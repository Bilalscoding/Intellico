import type { PaperMetadata, SummaryResponse } from "@/types";

const getBaseUrl = () =>
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:2750";

export async function healthCheck(): Promise<{ status: string }> {
  const res = await fetch(`${getBaseUrl()}/health`);
  if (!res.ok) throw new Error("Health check failed");
  return res.json();
}

export async function uploadPdf(file: File): Promise<{
  paper_id: string;
  status: string;
  data: {
    filename: string;
    word_count: number;
    page_count: number;
    sections: string[];
    metadata?: PaperMetadata;
  };
}> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${getBaseUrl()}/api/upload`, {
    method: "POST",
    body: formData,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Upload failed");
  return data;
}

type StreamEvent<T> =
  | { type: "progress"; message: string }
  | { type: "error"; error: string }
  | { type: "complete"; data: T };

async function readStream<T>(response: Response, onProgress?: (message: string) => void): Promise<T> {
  if (!response.body) throw new Error("The server sent an empty response.");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      pending += value;
      const lines = pending.split("\n");
      pending = lines.pop() ?? "";
      for (const line of lines) {
        if (!line.startsWith("data:")) continue;
        const event: StreamEvent<T> = JSON.parse(line.slice(5));
        if (event.type === "complete") return event.data;
        if (event.type === "error") throw new Error(event.error);
        if (event.type === "progress") onProgress?.(event.message);
      }
    }
    throw new Error("The server closed the stream before sending a result.");
  } finally {
    await reader.cancel().catch(() => {});
  }
}

export async function getSummary(paperId: string, onProgress?: (message: string) => void, signal?: AbortSignal): Promise<SummaryResponse> {
  const res = await fetch(`${getBaseUrl()}/api/summarize/${paperId}`, { signal });
  if (res.ok && res.headers.get("content-type")?.includes("text/event-stream")) {
    return readStream<SummaryResponse>(res, onProgress);
  }
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Summary failed");
  return data;
}

export async function askQuestion(
  paperId: string,
  question: string
): Promise<{ paper_id: string; question: string; answer: string; num_chunks_used: number }> {
  const res = await fetch(`${getBaseUrl()}/api/qa/${paperId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Q&A failed");
  return data;
}

export async function getFlowchart(paperId: string, onProgress?: (message: string) => void, signal?: AbortSignal): Promise<Blob> {
  const res = await fetch(`${getBaseUrl()}/api/flowchart/${paperId}`, { signal });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error((data as { error?: string }).error || "Flowchart generation failed");
  }
  if (res.headers.get("content-type")?.includes("text/event-stream")) {
    const result = await readStream<{ svg: string }>(res, onProgress);
    const bytes = Uint8Array.from(atob(result.svg), (character) => character.charCodeAt(0));
    return new Blob([bytes], { type: "image/svg+xml" });
  }
  return res.blob();
}

export async function getPaperStatus(paperId: string): Promise<{
  paper_id: string;
  status: "processing" | "ready";
  message: string;
  chunks_count?: number;
}> {
  const res = await fetch(`${getBaseUrl()}/api/status/${paperId}`);
  const data = await res.json();
  if (!res.ok && res.status !== 202) throw new Error(data.error || "Status check failed");
  return data;
}

export async function getPaper(paperId: string): Promise<{
  paper_id: string;
  filename?: string;
  extracted_metadata?: PaperMetadata;
  metadata_extracted: boolean;
  metadata_extracted_at?: string;
  processing_error?: string;
}> {
  const res = await fetch(`${getBaseUrl()}/api/paper/${paperId}`);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Failed to fetch paper");
  return data;
}
