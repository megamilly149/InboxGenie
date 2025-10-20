import Link from "next/link";

export default function Home() {
  const tiles = [
    {
      href: "/chat",
      title: "Chat",
      desc: "Converse with InboxGenie for email help.",
    },
    {
      href: "/summarize",
      title: "Summarize",
      desc: "Turn walls of text into key points.",
    },
    {
      href: "/categorize",
      title: "Categorize",
      desc: "Predict the right inbox category.",
    },
    {
      href: "/draft",
      title: "Draft",
      desc: "Generate polished emails by tone.",
    },
    {
      href: "/suggest",
      title: "Suggest (RAG)",
      desc: "Answer questions from your emails.",
    },
    {
      href: "/upload",
      title: "Upload",
      desc: "Add files or JSON to the knowledge base.",
    },
  ];

  return (
    <div className="mx-auto max-w-6xl px-4 py-16">
      <div className="text-center">
        <div className="inline-flex items-center gap-3 rounded-full border px-4 py-2 text-sm text-muted-foreground">
          <span className="text-lg">🧠</span> InboxGenie — AI‑Powered Email
          Assistant
        </div>
        <h1 className="mt-6 text-balance text-5xl font-bold tracking-tight">
          Make email effortless
        </h1>
        <p className="mt-4 text-muted-foreground text-lg">
          Chat, summarize, categorize, draft, and suggest answers — all in a
          sleek, demo-friendly UI.
        </p>
        <div className="mt-8 inline-flex gap-3">
          <Link
            href="/chat"
            className="rounded-md bg-primary px-5 py-3 text-primary-foreground shadow-xs hover:bg-primary/90"
          >
            Open Chat
          </Link>
          <Link
            href="/suggest"
            className="rounded-md border px-5 py-3 hover:bg-accent"
          >
            Try RAG Suggest
          </Link>
        </div>
      </div>

      <div className="mt-16 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {tiles.map((t) => (
          <Link
            key={t.href}
            href={t.href}
            className="group rounded-xl border p-6 transition-colors hover:bg-accent"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-semibold">{t.title}</h3>
              <span className="transition-transform group-hover:translate-x-1">
                →
              </span>
            </div>
            <p className="mt-2 text-sm text-muted-foreground">{t.desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
