"use client";

import { useEffect, useRef, useState } from "react";
import { api, ChatMessage } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Markdown } from "@/components/ui/markdown";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { useLocalStorage } from "@/lib/hooks/useLocalStorage";
import { cn } from "@/lib/utils";

function Bubble({ role, content }: ChatMessage) {
  const isUser = role === "user";
  const isAssistant = role === "assistant";
  return (
    <div className={cn("flex", isUser ? "justify-end" : "justify-start")}>
      <div
        className={cn(
          "max-w-[80%] rounded-xl px-4 py-3 shadow-sm",
          isUser ? "bg-primary text-primary-foreground" : "bg-accent",
        )}
      >
        {isAssistant ? (
          <Markdown content={content} className="text-sm" />
        ) : (
          <div className="text-sm">{content}</div>
        )}
      </div>
    </div>
  );
}

export default function ChatPage() {
  const [messages, setMessages] = useLocalStorage<ChatMessage[]>(
    "inboxgenie:chat",
    [],
  );
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight });
  }, [messages.length, loading]);

  async function send() {
    const text = input.trim();
    if (!text) return;
    const newMessages: ChatMessage[] = [
      ...messages,
      { role: "user" as const, content: text },
    ];
    setMessages(newMessages);
    setInput("");
    setLoading(true);
    try {
      const res = await api.chat({ messages: newMessages });
      setMessages([
        ...newMessages,
        { role: "assistant" as const, content: res.reply },
      ]);
    } catch (e: unknown) {
      const errorMessage =
        e instanceof Error ? e.message : "Unknown error occurred";
      setMessages([
        ...newMessages,
        { role: "assistant" as const, content: `Error: ${errorMessage}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function clearChat() {
    setMessages([]);
  }

  return (
    <div className="grid h-[calc(100vh-140px)] grid-rows-[1fr_auto] gap-4">
      <div
        ref={listRef}
        className="rounded-xl border bg-card p-4 shadow-sm overflow-y-auto"
      >
        {messages.length === 0 ? (
          <div className="grid h-full place-content-center text-center text-muted-foreground">
            <div>
              <div className="text-4xl">💬</div>
              <p className="mt-2 text-sm">
                Start a conversation with InboxGenie
              </p>
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {messages.map((m, i) => (
              <Bubble
                key={`message-${i}-${m.content.slice(0, 20)}`}
                role={m.role}
                content={m.content}
              />
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="flex items-center gap-2 rounded-xl bg-accent px-4 py-3 text-sm">
                  <Spinner /> <span>Thinking…</span>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="flex items-end gap-2">
        <Textarea
          placeholder="Type a message…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              void send();
            }
          }}
          className="min-h-[56px] flex-1"
        />
        <Button onClick={send} disabled={loading}>
          {loading ? "Sending…" : "Send"}
        </Button>
        <Button variant="outline" onClick={clearChat}>
          Clear
        </Button>
      </div>
    </div>
  );
}
