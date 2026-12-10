"use client";

import { useEffect, useState } from "react";
import { Copy, Loader2 } from "lucide-react";
import { getSummary, getPaperStatus } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/Tabs";
import { cleanMarkdown } from "@/lib/utils";
import { toast } from "sonner";

function truncateBySentences(text: string, count: number): string {
  const sentences = text.match(/[^.!?]+[.!?]+/g) || [text];
  return sentences.slice(0, count).join(" ").trim() || text;
}

export function SummaryTabs({ paperId }: { paperId: string }) {
  const [summary, setSummary] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [progress, setProgress] = useState("Generating summary…");
  const [sections, setSections] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    const loadSummary = async () => {
      try {
        const status = await getPaperStatus(paperId);
        if (controller.signal.aborted) return;
        if (status.status === "processing") {
          setProcessing(true);
          timer = setTimeout(loadSummary, 2000);
          return;
        }

        setProcessing(false);
        const result = await getSummary(paperId, setProgress, controller.signal);
        setSummary(result.summary);
        setSections(result.section_summaries ?? {});
        setLoading(false);
      } catch (error) {
        if (controller.signal.aborted) return;
        setError(error instanceof Error ? error.message : "Failed to load summary");
        setProcessing(false);
        setLoading(false);
      }
    };

    void loadSummary();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [paperId]);

  const handleCopy = () => {
    if (!summary) return;
    navigator.clipboard.writeText(summary);
    toast.success("Summary copied to clipboard.");
  };

  if (processing) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 p-8">
        <Loader2 className="h-8 w-8 animate-spin text-neutral-400" />
        <p className="text-sm text-neutral-600">Paper is still being processed...</p>
        <p className="text-xs text-neutral-500">This typically takes 1-2 minutes after upload.</p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center gap-3 p-8">
        <Loader2 className="h-8 w-8 animate-spin text-neutral-400" />
        <p role="status" className="text-sm text-neutral-500">{progress}</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 p-8">
        <p className="text-sm text-red-600">{error}</p>
        <Button variant="outline" onClick={() => window.location.reload()}>
          Retry
        </Button>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="flex flex-1 items-center justify-center p-8 text-sm text-neutral-500">
        No summary available.
      </div>
    );
  }

  const short = truncateBySentences(summary, 2);
  const medium = truncateBySentences(summary, 4);
  const isShortTruncated = short.length < summary.length;
  const isMediumTruncated = medium.length < summary.length;

  return (
    <div className="flex flex-1 flex-col gap-4 overflow-y-auto p-6">
      <div className="flex items-center justify-between gap-4">
        <Tabs defaultValue="detailed" className="flex-1">
          <TabsList className="w-fit">
            <TabsTrigger value="short">
              Short {isShortTruncated && "(UI truncated)"}
            </TabsTrigger>
            <TabsTrigger value="medium">
              Medium {isMediumTruncated && "(UI truncated)"}
            </TabsTrigger>
            <TabsTrigger value="detailed">Detailed</TabsTrigger>
          </TabsList>
          <div className="mt-4">
            <TabsContent value="short">
              <Card className="prose prose-sm max-w-none">
                <p className="whitespace-pre-wrap text-neutral-700">{cleanMarkdown(short)}</p>
              </Card>
            </TabsContent>
            <TabsContent value="medium">
              <Card className="prose prose-sm max-w-none">
                <p className="whitespace-pre-wrap text-neutral-700">{cleanMarkdown(medium)}</p>
              </Card>
            </TabsContent>
            <TabsContent value="detailed">
              <Card className="prose prose-sm max-w-none">
                <p className="whitespace-pre-wrap text-neutral-700">{cleanMarkdown(summary)}</p>
              </Card>
            </TabsContent>
          </div>
        </Tabs>
        <Button variant="ghost" size="sm" className="shrink-0 gap-2" onClick={handleCopy}>
          <Copy className="h-4 w-4" />
          Copy
        </Button>
      </div>
      {Object.entries(sections).map(([section, text]) => (
        <Card key={section}>
          <h3 className="font-semibold capitalize">{section}</h3>
          <p className="mt-2 whitespace-pre-wrap text-neutral-700">{cleanMarkdown(text)}</p>
        </Card>
      ))}
    </div>
  );
}
