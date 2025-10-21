"use client";

import { useAuth } from "@clerk/nextjs";
import { useEffect, useState } from "react";
import { API_BASE } from "@/lib/utils";

type ModelOption = {
  id: string;
  model_code: string;
  display_name: string;
  provider?: string | null;
  is_default: boolean;
  is_active: boolean;
  sort_order?: number | null;
};

type UserOption = {
  id: string;
  option_type: "threshold" | "max_results";
  value: number;
  label: string;
  is_default: boolean;
  sort_order?: number | null;
};

type SettingsOptionsResponse = {
  models: ModelOption[];
  thresholds: UserOption[];
  max_results: UserOption[];
};

const STORAGE_KEY = "ragSettings";

export default function SettingsPage() {
  const { getToken } = useAuth();

  const [models, setModels] = useState<ModelOption[]>([]);
  const [thresholds, setThresholds] = useState<UserOption[]>([]);
  const [maxResults, setMaxResults] = useState<UserOption[]>([]);

  const [selectedModel, setSelectedModel] = useState<string>("");
  const [selectedThreshold, setSelectedThreshold] = useState<number>(0.3);
  const [selectedMaxResults, setSelectedMaxResults] = useState<number>(10);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    async function loadOptions() {
      try {
        setLoading(true);
        setError(null);

        const token = await getToken();
        if (!token) {
          throw new Error("Please sign in to load settings.");
        }

        const res = await fetch(`${API_BASE}/settings/options`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (!res.ok) {
          throw new Error(`Failed to load settings: ${res.status}`);
        }

        const data: SettingsOptionsResponse = await res.json();
        setModels(data.models ?? []);
        setThresholds(data.thresholds ?? []);
        setMaxResults(data.max_results ?? []);

        const saved = localStorage.getItem(STORAGE_KEY);
        const defaultModel =
          data.models.find((m) => m.is_default)?.model_code ||
          data.models[0]?.model_code ||
          "";
        const defaultThreshold =
          data.thresholds.find((t) => t.is_default)?.value ?? 0.3;
        const defaultMaxResults =
          data.max_results.find((m) => m.is_default)?.value ?? 10;

        if (saved) {
          try {
            const parsed = JSON.parse(saved);
            setSelectedModel(parsed.model || defaultModel);
            setSelectedThreshold(
              typeof parsed.threshold === "number"
                ? parsed.threshold
                : defaultThreshold,
            );
            setSelectedMaxResults(
              typeof parsed.maxResults === "number"
                ? parsed.maxResults
                : defaultMaxResults,
            );
          } catch {
            setSelectedModel(defaultModel);
            setSelectedThreshold(defaultThreshold);
            setSelectedMaxResults(defaultMaxResults);
          }
        } else {
          setSelectedModel(defaultModel);
          setSelectedThreshold(defaultThreshold);
          setSelectedMaxResults(defaultMaxResults);
        }
      } catch (err) {
        console.error("Failed to load settings options", err);
        setError(
          err instanceof Error ? err.message : "Failed to load settings.",
        );
      } finally {
        setLoading(false);
      }
    }

    void loadOptions();
  }, [getToken]);

  const handleSave = () => {
    setSaving(true);
    setSuccess(false);

    try {
      const payload = {
        model: selectedModel,
        threshold: selectedThreshold,
        maxResults: selectedMaxResults,
      };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
      setSuccess(true);
      setTimeout(() => setSuccess(false), 3000);
    } catch {
      setError("Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="text-center">
          <div className="mb-4 text-lg font-medium">Loading settings...</div>
          <div className="h-2 w-48 overflow-hidden rounded bg-gray-200">
            <div className="h-full w-1/2 animate-pulse bg-blue-600" />
          </div>
        </div>
      </div>
    );
  }

  if (error && !models.length) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="max-w-md rounded-lg border border-red-200 bg-red-50 p-6 text-center">
          <div className="mb-2 text-lg font-semibold text-red-800">
            Error Loading Settings
          </div>
          <p className="text-sm text-red-600">{error}</p>
          <button
            onClick={() => window.location.reload()}
            type="button"
            className="mt-4 rounded bg-red-600 px-4 py-2 text-sm text-white hover:bg-red-700"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl p-6">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="mt-2 text-muted-foreground">
          Tune the default model and retrieval behaviour for InboxGenie.
        </p>
      </div>

      <div className="space-y-8 rounded-lg border bg-card p-6">
        <div>
          <label htmlFor="model" className="mb-2 block text-sm font-medium">
            Model
            <span className="ml-2 text-xs text-muted-foreground">
              (Default:{" "}
              {models.find((m) => m.is_default)?.display_name || "GPT OSS 120B"}
              )
            </span>
          </label>
          <select
            id="model"
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            className="w-full rounded-md border bg-background p-2.5 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            {models.map((model) => (
              <option key={model.id} value={model.model_code}>
                {model.display_name}
                {model.is_default ? " (Default)" : ""}
              </option>
            ))}
          </select>
          <p className="mt-1 text-xs text-muted-foreground">
            The LLM model InboxGenie will use by default.
          </p>
        </div>

        <div>
          <label htmlFor="threshold" className="mb-2 block text-sm font-medium">
            Similarity Threshold
            <span className="ml-2 text-xs text-muted-foreground">
              (Default: {thresholds.find((t) => t.is_default)?.label || "0.30"})
            </span>
          </label>
          <select
            id="threshold"
            value={selectedThreshold}
            onChange={(e) => setSelectedThreshold(Number(e.target.value))}
            className="w-full rounded-md border bg-background p-2.5 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            {thresholds.map((threshold) => (
              <option key={threshold.id} value={threshold.value}>
                {threshold.label}
                {threshold.is_default ? " (Default)" : ""}
              </option>
            ))}
          </select>
          <p className="mt-1 text-xs text-muted-foreground">
            Minimum similarity required for a chunk to appear in RAG results.
          </p>
        </div>

        <div>
          <label
            htmlFor="maxResults"
            className="mb-2 block text-sm font-medium"
          >
            Maximum Results
            <span className="ml-2 text-xs text-muted-foreground">
              (Default: {maxResults.find((m) => m.is_default)?.label || "10"})
            </span>
          </label>
          <select
            id="maxResults"
            value={selectedMaxResults}
            onChange={(e) => setSelectedMaxResults(Number(e.target.value))}
            className="w-full rounded-md border bg-background p-2.5 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            {maxResults.map((option) => (
              <option key={option.id} value={option.value}>
                {option.label}
                {option.is_default ? " (Default)" : ""}
              </option>
            ))}
          </select>
          <p className="mt-1 text-xs text-muted-foreground">
            Maximum number of chunks InboxGenie will retrieve per query.
          </p>
        </div>

        <div className="flex items-center gap-4 border-t pt-6">
          <button
            onClick={handleSave}
            disabled={saving}
            type="button"
            className="rounded-md bg-blue-600 px-6 py-2.5 text-sm font-medium text-white transition-colors hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save Settings"}
          </button>

          {success && (
            <div className="flex items-center gap-2 text-sm font-medium text-green-600">
              <svg
                className="h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M5 13l4 4L19 7"
                />
              </svg>
              Settings saved successfully!
            </div>
          )}

          {error && (
            <div className="text-sm font-medium text-red-600">{error}</div>
          )}
        </div>

        <div className="rounded-md border border-blue-200 bg-blue-50 p-4">
          <h3 className="mb-2 text-sm font-semibold text-blue-900">
            About These Settings
          </h3>
          <ul className="space-y-1 text-xs text-blue-800">
            <li>• Options are defined by the backend configuration.</li>
            <li>• Preferences are stored locally in your browser.</li>
            <li>
              • Apply these when calling the `/suggest` endpoint manually.
            </li>
            <li>• Adjust as needed before running demos.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
