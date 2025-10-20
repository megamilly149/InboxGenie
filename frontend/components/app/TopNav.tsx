"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { UserButton } from "@clerk/nextjs";
import { api } from "@/lib/api";
import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";

const links = [
  { href: "/chat", label: "Chat" },
  { href: "/summarize", label: "Summarize" },
  { href: "/categorize", label: "Categorize" },
  { href: "/draft", label: "Draft" },
  { href: "/suggest", label: "Suggest" },
  { href: "/upload", label: "Upload" },
  { href: "/settings", label: "Settings" },
];

export function TopNav() {
  const pathname = usePathname();
  const [status, setStatus] = useState<"loading" | "healthy" | "unhealthy">(
    "loading",
  );

  useEffect(() => {
    api
      .health()
      .then((r) => setStatus(r.status === "healthy" ? "healthy" : "unhealthy"))
      .catch(() => setStatus("unhealthy"));
  }, []);

  return (
    <header className="sticky top-0 z-40 w-full border-b bg-background/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
        <Link href="/" className="flex items-center gap-2">
          <span className="text-2xl">🧠</span>
          <span className="font-semibold">InboxGenie</span>
        </Link>

        <nav className="ml-6 hidden items-center gap-4 md:flex">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={cn(
                "rounded-md px-3 py-2 text-sm hover:bg-accent",
                pathname?.startsWith(l.href) &&
                  "bg-accent text-accent-foreground",
              )}
            >
              {l.label}
            </Link>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-3">
          <span
            title={status}
            className={cn(
              "inline-block size-2 rounded-full",
              status === "loading" && "bg-muted-foreground",
              status === "healthy" && "bg-emerald-500",
              status === "unhealthy" && "bg-red-500",
            )}
          />
          <UserButton
            afterSignOutUrl="/"
            appearance={{
              elements: {
                avatarBox: "h-8 w-8",
              },
            }}
          />
        </div>
      </div>
      <div className="md:hidden border-t">
        <nav className="mx-auto flex max-w-6xl items-center gap-1 overflow-x-auto px-2 py-2">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={cn(
                "whitespace-nowrap rounded-md px-3 py-2 text-sm hover:bg-accent",
                pathname?.startsWith(l.href) &&
                  "bg-accent text-accent-foreground",
              )}
            >
              {l.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
