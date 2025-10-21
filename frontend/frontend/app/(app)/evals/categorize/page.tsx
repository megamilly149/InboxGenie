"use client";

import { useAuth } from "@clerk/nextjs";
import { useCallback, useEffect, useMemo, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { EmailCategory } from "@/lib/api";
import {
  type CategorizationEvalSample,
  fetchCategorizationQuestions,
  submitCategorizationAnswer,
} from "@/lib/evals";

const CATEGORY_LABELS: Record<EmailCategory, string> = {
  primary: "Primary",
  social: "Social",
  promotions: "Promotions",
  updates: "Updates",
  forums: "Forums",
  spam: "Spam",
};

export default function CategorizationEvalPage() {
  const { getToken } = useAuth();

  const [categories, setCategories] = useState<EmailCategory[]>([]);
  const [queue, setQueue] = useState<CategorizationEvalSample[]>([]);
  const [completed, setCompleted] = useState(0);
  const [loadingAnswer, setLoadingAnswer] = useState(false);
  const [loadingBatch, setLoadingBatch] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const currentSample = queue.at(0) ?? null;

  const loadBatch = useCallback(async () => {
    setLoadingBatch(true);
    setError(null);
    try {
      const token = await getToken();
      const data = await fetchCategorizationQuestions(token, 25);
      setCategories(data.categories);
      if (data.samples.length > 0) {
        setQueue((prev) => [...prev, ...data.samples]);
      }
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Unable to load questions";
      setError(message);
    } finally {
      setLoadingBatch(false);
    }
  }, [getToken]);

  useEffect(() => {
    void loadBatch();
  }, [loadBatch]);

  const handleAnswer = useCallback(
    async (category: EmailCategory) => {
      if (!currentSample) return;
      setLoadingAnswer(true);
      setError(null);
      try {
        const token = await getToken();
        await submitCategorizationAnswer(
          token,
          currentSample.sample_id,
          category,
        );
        setCompleted((prev) => prev + 1);
        setQueue((prev) => prev.slice(1));
        if (queue.length <= 1) {
          void loadBatch();
        }
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to save answer";
        setError(message);
      } finally {
        setLoadingAnswer(false);
      }
    },
    [currentSample, getToken, queue.length, loadBatch],
  );

  const handleSkip = useCallback(() => {
    if (!currentSample) return;
    setQueue((prev) => prev.slice(1));
    if (queue.length <= 1) {
      void loadBatch();
    }
  }, [currentSample, queue.length, loadBatch]);

  const remaining = useMemo(() => queue.length, [queue.length]);

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Categorization Evaluation</h1>
          <p className="text-sm text-muted-foreground">
            Read each email carefully and choose the category that best fits.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Badge variant="secondary">Completed: {completed}</Badge>
          <Badge variant="outline">Remaining: {remaining}</Badge>
        </div>
      </header>

      {error && (
        <div className="rounded-md border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {currentSample ? (
        <div className="space-y-5 rounded-xl border bg-card p-6 shadow-sm">
          <div className="space-y-1">
            {currentSample.email_subject && (
              <h2 className="text-lg font-semibold">
                {currentSample.email_subject}
              </h2>
            )}
            <p className="text-sm text-muted-foreground">
              Prompt:{" "}
              <span className="font-medium">
                {currentSample.prompt_version}
              </span>
            </p>
          </div>

          <div className="h-px w-full bg-border" />

          <div className="whitespace-pre-wrap rounded-lg border bg-muted/50 p-4 text-sm leading-relaxed">
            {currentSample.email_text}
          </div>

          <div className="space-y-3">
            <p className="text-sm font-medium text-muted-foreground">
              Select the matching category:
            </p>
            <div className="flex flex-wrap gap-2">
              {categories.map((category) => (
                <Button
                  key={category}
                  variant="outline"
                  disabled={loadingAnswer}
                  onClick={() => {
                    void handleAnswer(category);
                  }}
                >
                  {CATEGORY_LABELS[category]}
                </Button>
              ))}
            </div>
          </div>

          <div className="flex justify-end">
            <Button
              variant="ghost"
              onClick={handleSkip}
              disabled={loadingAnswer}
            >
              Skip
            </Button>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border bg-muted/30 p-8 text-center">
          {loadingBatch ? (
            <p className="text-sm text-muted-foreground">
              Loading more emails…
            </p>
          ) : (
            <div className="space-y-2">
              <p className="text-base font-medium">All caught up!</p>
              <p className="text-sm text-muted-foreground">
                You&apos;ve completed the available evaluation emails. Thank
                you!
              </p>
              <Button onClick={() => void loadBatch()} variant="outline">
                Refresh
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
