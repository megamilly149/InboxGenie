"use client";

import { useAuth } from "@clerk/nextjs";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  type CategorizationEvalStatsResponse,
  downloadCategorizationExport,
  fetchCategorizationStats,
} from "@/lib/evals";

function formatPercent(value: number | null): string {
  if (value === null || Number.isNaN(value)) return "N/A";
  return `${(value * 100).toFixed(1)}%`;
}

export default function CategorizationDashboardPage() {
  const { getToken } = useAuth();
  const [stats, setStats] = useState<CategorizationEvalStatsResponse | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const token = await getToken();
        const data = await fetchCategorizationStats(token, 1);
        setStats(data);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to load stats";
        setError(message);
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, [getToken]);

  const handleDownload = async (format: "jsonl" | "json" | "csv") => {
    try {
      setDownloading(true);
      const token = await getToken();
      const blob = await downloadCategorizationExport(token, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `categorization-export.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to export";
      setError(message);
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">
            Categorization Eval Dashboard
          </h1>
          <p className="text-sm text-muted-foreground">
            Track model accuracy compared to human consensus.
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={downloading}
            onClick={() => void handleDownload("json")}
          >
            JSON
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={downloading}
            onClick={() => void handleDownload("jsonl")}
          >
            JSONL
          </Button>
          <Button
            size="sm"
            disabled={downloading}
            onClick={() => void handleDownload("csv")}
          >
            CSV
          </Button>
        </div>
      </header>

      {error && (
        <div className="rounded-md border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-sm text-muted-foreground">Loading stats…</p>
      ) : stats ? (
        <div className="space-y-6">
          <section className="rounded-xl border bg-card p-6 shadow-sm">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Model Accuracy</h2>
              <Badge variant="outline">Samples: {stats.total_samples}</Badge>
            </div>
            {stats.models.length === 0 ? (
              <p className="mt-4 text-sm text-muted-foreground">
                No predictions recorded yet.
              </p>
            ) : (
              <div className="mt-6 space-y-6">
                <div className="overflow-x-auto">
                  <div className="flex items-end gap-6 pb-4">
                    {[...stats.models]
                      .sort((a, b) => {
                        // Sort by accuracy descending (highest first)
                        // Handle null values - put them at the end
                        if (a.accuracy === null && b.accuracy === null)
                          return 0;
                        if (a.accuracy === null) return 1;
                        if (b.accuracy === null) return -1;
                        return b.accuracy - a.accuracy;
                      })
                      .map((model) => {
                        const pct = model.accuracy ? model.accuracy * 100 : 0;
                        return (
                          <div
                            key={model.model_name}
                            className="flex min-w-[90px] flex-col items-center gap-2"
                          >
                            <div className="flex h-48 w-12 flex-col justify-end rounded bg-muted/40">
                              <div
                                className="w-full rounded-t bg-primary transition-all"
                                style={{ height: `${Math.max(pct, 2)}%` }}
                                aria-label={`${model.model_name} accuracy bar`}
                              />
                            </div>
                            <span className="text-xs font-medium text-muted-foreground">
                              {formatPercent(model.accuracy)}
                            </span>
                            <span className="text-xs text-center text-muted-foreground">
                              {model.model_name}
                            </span>
                          </div>
                        );
                      })}
                  </div>
                </div>
                <div className="space-y-3">
                  {[...stats.models]
                    .sort((a, b) => {
                      // Sort by accuracy descending (highest first)
                      // Handle null values - put them at the end
                      if (a.accuracy === null && b.accuracy === null) return 0;
                      if (a.accuracy === null) return 1;
                      if (b.accuracy === null) return -1;
                      return b.accuracy - a.accuracy;
                    })
                    .map((model) => (
                      <div
                        key={model.model_name}
                        className="rounded-lg border px-4 py-3"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                          <span className="font-medium">
                            {model.model_name}
                          </span>
                          <span className="text-muted-foreground">
                            {model.correct}/{model.total_evaluable} correct •{" "}
                            {formatPercent(model.accuracy)}
                          </span>
                        </div>
                        <div className="mt-2 flex flex-wrap gap-3 text-xs text-muted-foreground">
                          <span>Incorrect: {model.incorrect}</span>
                          <span>Needs review: {model.needs_review}</span>
                          <span>Pending votes: {model.pending}</span>
                        </div>
                      </div>
                    ))}
                </div>
              </div>
            )}
          </section>

          <section className="rounded-xl border bg-card p-6 shadow-sm">
            <h2 className="text-lg font-semibold">Samples Needing Attention</h2>
            <div className="mt-4 grid gap-6 md:grid-cols-2">
              <div>
                <h3 className="text-sm font-medium">Need more votes</h3>
                <p className="text-xs text-muted-foreground mb-2">
                  Minimum votes required: {stats.min_votes}
                </p>
                <ul className="space-y-1 text-sm">
                  {stats.pending_samples.length === 0 ? (
                    <li className="text-muted-foreground">None 🎉</li>
                  ) : (
                    stats.pending_samples.map((sample) => (
                      <li
                        key={sample.sample_id}
                        className="rounded-md border px-3 py-2"
                      >
                        <div className="text-sm font-medium">
                          {sample.email_subject ||
                            sample.email_preview ||
                            sample.external_id}
                        </div>
                        <div className="flex items-center justify-between text-xs text-muted-foreground">
                          <span>ID: {sample.external_id}</span>
                          <span>votes: {sample.total_votes}</span>
                        </div>
                      </li>
                    ))
                  )}
                </ul>
              </div>
              <div>
                <h3 className="text-sm font-medium">Needs review (ties)</h3>
                <ul className="mt-2 space-y-1 text-sm">
                  {stats.needs_review_samples.length === 0 ? (
                    <li className="text-muted-foreground">None 🎯</li>
                  ) : (
                    stats.needs_review_samples.map((sample) => (
                      <li
                        key={sample.sample_id}
                        className="rounded-md border px-3 py-2"
                      >
                        <div className="text-sm font-medium">
                          {sample.email_subject ||
                            sample.email_preview ||
                            sample.external_id}
                        </div>
                        <div className="flex items-center justify-between text-xs text-muted-foreground">
                          <span>ID: {sample.external_id}</span>
                          <span>votes: {sample.total_votes}</span>
                        </div>
                      </li>
                    ))
                  )}
                </ul>
              </div>
            </div>
          </section>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">No data yet.</p>
      )}
    </div>
  );
}
