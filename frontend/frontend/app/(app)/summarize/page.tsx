"use client";

import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Markdown } from "@/components/ui/markdown";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";
import { downloadText } from "@/lib/utils";

export default function SummarizePage() {
  const [text, setText] = useState("");
  const [summary, setSummary] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const tooShort = text.trim().length > 0 && text.trim().length < 20;

  async function run() {
    setLoading(true);
    setSummary(null);
    try {
      const res = await api.summarize({ text });
      setSummary(res.summary);
    } catch (e: unknown) {
      const errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setSummary(`Error: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="space-y-3">
        <h2 className="text-2xl font-semibold">Summarize</h2>
        <Textarea
          placeholder="Paste email or text…"
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="min-h-[300px]"
        />
        {tooShort && (
          <Alert variant="warn">Input must be at least 20 characters.</Alert>
        )}
        <div className="flex gap-2">
          <Button
            onClick={run}
            disabled={loading || tooShort || text.trim().length === 0}
          >
            {loading ? "Summarizing…" : "Summarize"}
          </Button>
          <Button variant="outline" onClick={() => setText("")}>
            Clear
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Summary</CardTitle>
        </CardHeader>
        <CardContent>
          {summary ? (
            <div className="space-y-3">
              <Markdown content={summary} />
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  onClick={() => navigator.clipboard.writeText(summary)}
                >
                  Copy
                </Button>
                <Button
                  variant="outline"
                  onClick={() => downloadText("summary.txt", summary)}
                >
                  Download .txt
                </Button>
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No summary yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
