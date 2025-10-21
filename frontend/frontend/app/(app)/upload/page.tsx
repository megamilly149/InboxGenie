"use client";

import { useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";

const DEFAULT_EMAIL = "meaganprice@student.fullsail.edu";

export default function UploadPage() {
  const [email, setEmail] = useState(DEFAULT_EMAIL);
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [json, setJson] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);

  async function uploadFile() {
    if (!file) return;
    setLoading(true);
    setStatus(null);
    try {
      const res = await api.ingestFile(file, email);
      setStatus(`${res.message} (chunks: ${res.chunks_processed})`);
    } catch (e: unknown) {
      const errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setStatus(`Error: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  }

  async function uploadJson() {
    setLoading(true);
    setStatus(null);
    try {
      const parsed = JSON.parse(json);
      const res = await api.ingestJson({ email, json_data: parsed });
      setStatus(`${res.message} (chunks: ${res.chunks_processed})`);
    } catch (e: unknown) {
      const errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setStatus(`Error: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-semibold">Upload</h2>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-3">
          <h3 className="text-lg font-semibold">File Upload</h3>
          <div className="grid gap-2 sm:grid-cols-[320px_1fr]">
            <Input
              placeholder="Email (used for association)"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <div className="flex gap-2">
              <Input
                ref={inputRef}
                type="file"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="flex-1"
              />
              <Button onClick={uploadFile} disabled={loading || !file}>
                {loading ? "Processing…" : "Process"}
              </Button>
            </div>
          </div>
          {status && (
            <Alert variant={status.startsWith("Error") ? "error" : "success"}>
              {status}
            </Alert>
          )}
        </div>

        <div className="space-y-3">
          <h3 className="text-lg font-semibold">JSON Paste</h3>
          <Textarea
            placeholder="Paste JSON here…"
            value={json}
            onChange={(e) => setJson(e.target.value)}
            className="min-h-[220px]"
          />
          <div className="flex gap-2">
            <Button onClick={uploadJson} disabled={loading || !json.trim()}>
              {loading ? "Ingesting…" : "Ingest JSON"}
            </Button>
            <Button variant="outline" onClick={() => setJson("")}>
              Clear
            </Button>
          </div>
          {status && (
            <Alert variant={status.startsWith("Error") ? "error" : "success"}>
              {status}
            </Alert>
          )}
        </div>
      </div>
    </div>
  );
}
