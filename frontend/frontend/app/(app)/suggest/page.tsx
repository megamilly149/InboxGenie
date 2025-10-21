"use client";

import { useMemo, useState } from "react";
import { Accordion, AccordionItem } from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Markdown } from "@/components/ui/markdown";
import { Progress } from "@/components/ui/progress";
import { Select } from "@/components/ui/select";
import { api } from "@/lib/api";

const DEFAULT_EMAIL = "meaganprice@student.fullsail.edu";

const personas = [
  {
    email: "sarah.johnson.dev@gmail.com",
    name: "Sarah Johnson",
    role: "Software Engineer",
    questions: [
      "What did Alex ask about Project Apollo?",
      "Which pull request was recently merged?",
      "Do I have any interview invitations?",
      "What did my mom say about dinner?",
      "Any hiking plans this weekend?",
    ],
  },
  {
    email: "david.chen.history@outlook.com",
    name: "David Chen",
    role: "History Teacher",
    questions: [
      "When is the faculty meeting?",
      "What did Susan send about WWII resources?",
      "Any parent questions about grades?",
      "What books did I borrow from the library?",
      "What's my gas bill amount?",
    ],
  },
  {
    email: "m.garcia.student@gmail.com",
    name: "Maria Garcia",
    role: "CS Student",
    questions: [
      "What was my grade on Assignment 3?",
      "When is the senior project meeting?",
      "What companies are at the career fair?",
      "Did Jake comment on my code?",
      "Any hackathon invitations?",
    ],
  },
  {
    email: DEFAULT_EMAIL,
    name: "Meagan Price",
    role: "Default Persona",
    questions: [
      "What emails do I have?",
      "Any important updates?",
      "Show me recent messages",
      "What needs my attention?",
    ],
  },
];

export default function SuggestPage() {
  const [email, setEmail] = useState(DEFAULT_EMAIL);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [chunks, setChunks] = useState<
    Array<{ text?: string; content?: string; [key: string]: unknown }>
  >([]);
  const [scores, setScores] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);

  const currentPersona = personas.find((p) => p.email === email) || personas[3];
  const joined = useMemo(
    () => scores.map((s) => s.toFixed(3)).join(", "),
    [scores],
  );

  async function run() {
    setLoading(true);
    setAnswer(null);
    setChunks([]);
    setScores([]);
    try {
      const res = await api.suggest({ email, question });
      setAnswer(res.answer);
      setChunks(res.chunks || []);
      setScores(res.similarity_scores || []);
    } catch (e: unknown) {
      const errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setAnswer(`Error: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold">Suggest (RAG)</h2>
        <Badge variant="outline">
          {currentPersona.name} - {currentPersona.role}
        </Badge>
      </div>

      <div className="space-y-4">
        <div className="grid gap-3 lg:grid-cols-[320px_1fr_auto]">
          <Select value={email} onChange={(e) => setEmail(e.target.value)}>
            {personas.map((p) => (
              <option key={p.email} value={p.email}>
                {p.name} ({p.email})
              </option>
            ))}
          </Select>
          <Input
            placeholder="Ask a question about this inbox…"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && question.trim()) {
                void run();
              }
            }}
          />
          <Button onClick={run} disabled={loading || !question.trim()}>
            {loading ? "Asking…" : "Ask"}
          </Button>
        </div>

        <div className="space-y-2">
          <p className="text-sm font-medium text-muted-foreground">
            Suggested questions:
          </p>
          <div className="flex flex-wrap gap-2">
            {currentPersona.questions.map((q, i) => (
              <button
                key={`question-${i}-${q.slice(0, 10)}`}
                type="button"
                onClick={() => setQuestion(q)}
                className="rounded-full border px-3 py-1.5 text-sm hover:bg-accent hover:text-accent-foreground transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="rounded-xl border bg-card p-5 shadow-sm">
        <h3 className="text-lg font-semibold">Answer</h3>
        <div className="mt-3">
          {answer ? (
            <Markdown content={answer} />
          ) : (
            <p className="text-sm text-muted-foreground">No answer yet.</p>
          )}
        </div>
      </div>

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold">Sources</h3>
          {scores.length > 0 && (
            <span className="text-xs text-muted-foreground">
              scores: {joined}
            </span>
          )}
        </div>
        {chunks.length === 0 ? (
          <p className="text-sm text-muted-foreground">No sources yet.</p>
        ) : (
          <Accordion>
            {chunks.map((c, idx) => (
              <AccordionItem
                key={idx}
                title={
                  <div className="flex w-full items-center justify-between">
                    <span className="truncate pr-4">Source #{idx + 1}</span>
                    <div className="flex w-56 items-center gap-2">
                      <Progress value={(scores[idx] || 0) * 100} />
                      <span className="text-xs text-muted-foreground w-12 text-right">
                        {(scores[idx] || 0).toFixed(2)}
                      </span>
                    </div>
                  </div>
                }
              >
                <pre className="whitespace-pre-wrap text-sm">
                  {String(
                    c?.text || c?.content || JSON.stringify(c, null, 2),
                  ).slice(0, 1000)}
                </pre>
              </AccordionItem>
            ))}
          </Accordion>
        )}
      </div>
    </div>
  );
}
