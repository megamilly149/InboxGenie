"use client";

import { useState, useMemo } from "react";
import { Accordion, AccordionItem } from "@/components/ui/accordion";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Markdown } from "@/components/ui/markdown";
import { Progress } from "@/components/ui/progress";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";
import { DEFAULT_EMAIL, personas } from "@/lib/personas";
import { cn } from "@/lib/utils";

const tones = [
  "professional",
  "casual",
  "formal",
  "friendly",
  "direct",
] as const;

type ContextItem = {
  id: string;
  type: "answer" | "chunk";
  content: string;
  preview: string;
  index?: number;
};

export default function DraftPage() {
  const [prompt, setPrompt] = useState("");
  const [tone, setTone] = useState<(typeof tones)[number]>("professional");
  const [draft, setDraft] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // RAG query state
  const [email, setEmail] = useState(DEFAULT_EMAIL);
  const [ragQuestion, setRagQuestion] = useState("");
  const [ragAnswer, setRagAnswer] = useState<string | null>(null);
  const [ragChunks, setRagChunks] = useState<
    Array<{ text?: string; content?: string; [key: string]: unknown }>
  >([]);
  const [ragScores, setRagScores] = useState<number[]>([]);
  const [ragLoading, setRagLoading] = useState(false);
  const [selectedContext, setSelectedContext] = useState<ContextItem[]>([]);
  const [contextType, setContextType] = useState<"answer" | "sources" | "both">("both");

  const joined = useMemo(
    () => ragScores.map((s) => s.toFixed(3)).join(", "),
    [ragScores],
  );

  async function runRAGQuery() {
    setRagLoading(true);
    setRagAnswer(null);
    setRagChunks([]);
    setRagScores([]);
    try {
      const res = await api.suggest({ email, question: ragQuestion });
      setRagAnswer(res.answer);
      setRagChunks(res.chunks || []);
      setRagScores(res.similarity_scores || []);
    } catch (e: unknown) {
      const errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setRagAnswer(`Error: ${errorMessage}`);
    } finally {
      setRagLoading(false);
    }
  }

  function addAnswerToContext() {
    if (!ragAnswer) return;
    const newItem: ContextItem = {
      id: `answer-${Date.now()}`,
      type: "answer",
      content: ragAnswer,
      preview: ragAnswer.slice(0, 100) + (ragAnswer.length > 100 ? "..." : ""),
    };
    setSelectedContext((prev) => [...prev, newItem]);
  }

  function addChunkToContext(chunkIndex: number) {
    const chunk = ragChunks[chunkIndex];
    if (!chunk) return;
    const content = String(chunk?.text || chunk?.content || "");
    const newItem: ContextItem = {
      id: `chunk-${chunkIndex}-${Date.now()}`,
      type: "chunk",
      content,
      preview: content.slice(0, 100) + (content.length > 100 ? "..." : ""),
      index: chunkIndex,
    };
    setSelectedContext((prev) => [...prev, newItem]);
  }

  function removeContextItem(id: string) {
    setSelectedContext((prev) => prev.filter((item) => item.id !== id));
  }

  function formatContextForPrompt(): string {
    if (selectedContext.length === 0) return "";

    const answerItems = selectedContext.filter((item) => item.type === "answer");
    const chunkItems = selectedContext.filter((item) => item.type === "chunk");

    // Filter based on contextType selection
    let includeAnswer = false;
    let includeSources = false;

    if (contextType === "answer") {
      includeAnswer = answerItems.length > 0;
    } else if (contextType === "sources") {
      includeSources = chunkItems.length > 0;
    } else {
      // "both"
      includeAnswer = answerItems.length > 0;
      includeSources = chunkItems.length > 0;
    }

    // If nothing to include, return empty
    if (!includeAnswer && !includeSources) return "";

    // Build improved prompt structure
    let contextText = "\n\n--- Additional Context (Use as Reference) ---\n";
    contextText +=
      "The following information from your inbox may be helpful in writing this email. ";
    contextText +=
      "Use it to inform your response, but the primary instruction above should guide ";
    contextText += "the email content.\n\n";

    if (includeAnswer && answerItems.length > 0) {
      contextText += "Answer from inbox query:\n";
      answerItems.forEach((item) => {
        contextText += `${item.content}\n\n`;
      });
    }

    if (includeSources && chunkItems.length > 0) {
      if (includeAnswer && answerItems.length > 0) {
        contextText += "\n";
      }
      contextText += "Source Documents:\n";
      chunkItems.forEach((item, idx) => {
        contextText += `${item.content}`;
        if (idx < chunkItems.length - 1) {
          contextText += "\n---\n";
        }
      });
    }

    return contextText;
  }

  async function run() {
    setLoading(true);
    setDraft(null);
    try {
      const contextText = formatContextForPrompt();
      // Improved prompt structure: primary instruction first, then context
      const combinedPrompt = contextText
        ? `Draft an email with the following instruction:\n${prompt}${contextText}`
        : prompt;
      const res = await api.draft({ prompt: combinedPrompt, tone });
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
      <div className="space-y-4">
        <h2 className="text-xl font-semibold">Draft Email</h2>
        <div className="space-y-2">
          <label htmlFor="prompt-textarea" className="text-sm font-medium">
            Prompt
          </label>
          <Textarea
            id="prompt-textarea"
            placeholder="What should the email be about?"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="min-h-[160px]"
          />
        </div>
        <div className="flex items-center gap-3">
          <label htmlFor="tone-select" className="text-sm font-medium">
            Tone
          </label>
          <div className="w-48">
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

        {/* RAG Query Section */}
        <div className="space-y-3 border-t pt-4">
          <h3 className="text-sm font-semibold">Search Your Inbox (RAG)</h3>
          <div className="space-y-2.5">
            <div className="space-y-1.5">
              <label htmlFor="email-select" className="text-xs font-medium text-muted-foreground">
                Email
              </label>
              <Select
                id="email-select"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              >
                {personas.map((p) => (
                  <option key={p.email} value={p.email}>
                    {p.name} ({p.email})
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="rag-question-input" className="text-xs font-medium text-muted-foreground">
                Question
              </label>
              <div className="flex gap-2">
                <Input
                  id="rag-question-input"
                  placeholder="Ask a question about this inbox…"
                  value={ragQuestion}
                  onChange={(e) => setRagQuestion(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && ragQuestion.trim()) {
                      void runRAGQuery();
                    }
                  }}
                />
                <Button
                  onClick={runRAGQuery}
                  disabled={ragLoading || !ragQuestion.trim()}
                  className="shrink-0"
                >
                  {ragLoading ? "Asking…" : "Ask"}
                </Button>
              </div>
            </div>
          </div>

          {/* Answer Section */}
          {ragAnswer && (
            <Card className="border">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm">Answer</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5 pt-0">
                <div className="text-sm">
                  <Markdown content={ragAnswer} />
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={addAnswerToContext}
                  disabled={selectedContext.some(
                    (item) => item.type === "answer" && item.content === ragAnswer,
                  )}
                  className="w-full"
                >
                  Add Answer to Context
                </Button>
              </CardContent>
            </Card>
          )}

          {/* Sources Section */}
          {ragChunks.length > 0 && (
            <div className="space-y-2.5">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold">Sources</h3>
                {ragScores.length > 0 && (
                  <span className="text-xs text-muted-foreground">
                    scores: {joined}
                  </span>
                )}
              </div>
              <Accordion>
                {ragChunks.map((c, idx) => {
                  const chunkContent = String(
                    c?.text || c?.content || JSON.stringify(c, null, 2),
                  );
                  const isAlreadyAdded = selectedContext.some(
                    (item) => item.type === "chunk" && item.index === idx,
                  );
                  return (
                    <AccordionItem
                      key={idx}
                      title={
                        <div className="flex w-full items-center justify-between">
                          <span className="truncate pr-4">Source #{idx + 1}</span>
                          <div className="flex items-center gap-2">
                            <Progress value={(ragScores[idx] || 0) * 100} />
                            <span className="text-xs text-muted-foreground w-12 text-right">
                              {(ragScores[idx] || 0).toFixed(2)}
                            </span>
                          </div>
                        </div>
                      }
                    >
                      <div className="space-y-2">
                        <pre className="whitespace-pre-wrap text-sm">
                          {chunkContent.slice(0, 1000)}
                        </pre>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => addChunkToContext(idx)}
                          disabled={isAlreadyAdded}
                        >
                          {isAlreadyAdded ? "Added to Context" : "Add to Context"}
                        </Button>
                      </div>
                    </AccordionItem>
                  );
                })}
              </Accordion>
            </div>
          )}

          {/* Selected Context Section */}
          {selectedContext.length > 0 && (
            <div className="space-y-3 border-t pt-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold">Selected Context</h3>
              </div>
              
              {/* Context Type Selector - Modern Toggle Group */}
              <div className="inline-flex items-center gap-1 p-1 bg-muted rounded-md border">
                <button
                  type="button"
                  onClick={() => setContextType("answer")}
                  className={cn(
                    "px-3 py-1.5 text-xs font-medium rounded transition-all",
                    contextType === "answer"
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  Answer
                </button>
                <button
                  type="button"
                  onClick={() => setContextType("sources")}
                  className={cn(
                    "px-3 py-1.5 text-xs font-medium rounded transition-all",
                    contextType === "sources"
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  Sources
                </button>
                <button
                  type="button"
                  onClick={() => setContextType("both")}
                  className={cn(
                    "px-3 py-1.5 text-xs font-medium rounded transition-all",
                    contextType === "both"
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  Both
                </button>
              </div>

              <div className="space-y-1.5">
                {selectedContext.map((item) => {
                  const isActive =
                    (contextType === "answer" && item.type === "answer") ||
                    (contextType === "sources" && item.type === "chunk") ||
                    contextType === "both";
                  
                  return (
                    <div
                      key={item.id}
                      className={cn(
                        "flex items-start justify-between gap-2 p-2.5 rounded-md border transition-all",
                        isActive
                          ? "bg-background border-border"
                          : "bg-muted/50 border-border/50 opacity-60"
                      )}
                    >
                      <div className="flex-1 min-w-0 space-y-0.5">
                        <div className="flex items-center gap-2">
                          <span className={cn(
                            "text-xs font-medium",
                            item.type === "answer" 
                              ? "text-primary" 
                              : "text-muted-foreground"
                          )}>
                            {item.type === "answer" ? "Answer" : `Source #${(item.index ?? 0) + 1}`}
                          </span>
                          {!isActive && (
                            <span className="text-xs text-muted-foreground/70">
                              excluded
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-muted-foreground line-clamp-1">
                          {item.preview}
                        </p>
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => removeContextItem(item.id)}
                        className="h-7 w-7 p-0 shrink-0"
                      >
                        ×
                      </Button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="flex gap-2">
          <Button onClick={run} disabled={loading || prompt.trim().length < 5}>
            {loading ? "Drafting…" : "Draft"}
          </Button>
          <Button
            variant="outline"
            onClick={() => {
              setPrompt("");
              setSelectedContext([]);
              setContextType("both");
            }}
          >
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
