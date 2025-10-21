"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { api, type CategorizeResponse, type EmailCategory } from "@/lib/api";
import { formatConfidence } from "@/lib/utils";

const palette: Record<
  EmailCategory,
  {
    label: string;
    variant: "primary" | "info" | "success" | "warning" | "default" | "danger";
  }
> = {
  primary: { label: "Primary", variant: "primary" },
  social: { label: "Social", variant: "info" },
  promotions: { label: "Promotions", variant: "success" },
  updates: { label: "Updates", variant: "warning" },
  forums: { label: "Forums", variant: "default" },
  spam: { label: "Spam", variant: "danger" },
};

const examples = [
  "Limited time offer! 50% off all products.",
  "Your order receipt and shipping confirmation.",
  "Reminder: Faculty meeting this Friday at 8 AM in the library.",
  "Hi Sarah, are you free for dinner next Friday?",
  "You have a new mention in r/scifi.",
  "URGENT: Suspicious activity detected on your account!",
];

export default function CategorizePage() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<CategorizeResponse | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    setResult(null);
    try {
      const res = await api.categorize({ text });
      setResult(res);
    } catch (e: unknown) {
      const _errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setResult({ category: "primary" as const, confidence: 0 });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="space-y-3">
        <h2 className="text-2xl font-semibold">Categorize</h2>
        <Textarea
          placeholder="Paste an email or message…"
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="min-h-[240px]"
        />
        <div className="flex flex-wrap gap-2 text-xs">
          {examples.map((ex, i) => (
            <button
              key={`example-${i}-${ex.slice(0, 10)}`}
              type="button"
              className="rounded-md border px-2 py-1 hover:bg-accent"
              onClick={() => setText(ex)}
            >
              Example {i + 1}
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <Button onClick={run} disabled={loading || text.trim().length < 5}>
            {loading ? "Categorizing…" : "Categorize"}
          </Button>
          <Button variant="outline" onClick={() => setText("")}>
            Clear
          </Button>
        </div>
      </div>

      <div className="space-y-4 rounded-xl border bg-card p-6 shadow-sm">
        <h3 className="text-lg font-semibold">Result</h3>
        {result ? (
          <div className="space-y-3">
            <Badge variant={palette[result.category].variant}>
              {palette[result.category].label}
            </Badge>
            <div className="flex items-center gap-3">
              <Progress
                value={result.confidence * 100}
                className="max-w-[320px]"
              />
              <span className="text-sm text-muted-foreground">
                {formatConfidence(result.confidence)} confidence
              </span>
            </div>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">No prediction yet.</p>
        )}
      </div>
    </div>
  );
}
