"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Markdown } from "@/components/ui/markdown";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";

const tones = [
  "professional",
  "casual",
  "formal",
  "friendly",
  "direct",
] as const;

export default function DraftPage() {
  const [prompt, setPrompt] = useState("");
  const [tone, setTone] = useState<(typeof tones)[number]>("professional");
  const [draft, setDraft] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    setDraft(null);
    try {
      const res = await api.draft({ prompt, tone });
      setDraft(res.draft);
    } catch (e: unknown) {
      const errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setDraft(`Error: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="space-y-3">
        <h2 className="text-2xl font-semibold">Draft Email</h2>
        <label htmlFor="prompt-textarea" className="text-sm font-medium">
          Prompt
        </label>
        <Textarea
          id="prompt-textarea"
          placeholder="What should the email be about?"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          className="min-h-[180px]"
        />
        <div className="flex items-center gap-3">
          <label htmlFor="tone-select" className="text-sm font-medium">
            Tone
          </label>
          <div className="w-56">
            <Select
              id="tone-select"
              value={tone}
              onChange={(e) => setTone(e.target.value as typeof tone)}
            >
              {tones.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </Select>
          </div>
        </div>
        <div className="flex gap-2">
          <Button onClick={run} disabled={loading || prompt.trim().length < 5}>
            {loading ? "Drafting…" : "Draft"}
          </Button>
          <Button variant="outline" onClick={() => setPrompt("")}>
            Clear
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Result</CardTitle>
        </CardHeader>
        <CardContent>
          {draft ? (
            <div className="space-y-3">
              <Markdown content={draft} />
              <Button
                variant="outline"
                onClick={() => navigator.clipboard.writeText(draft)}
              >
                Copy
              </Button>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No draft yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
