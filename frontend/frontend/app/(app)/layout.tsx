import type { ReactNode } from "react";
import { TopNav } from "@/components/app/TopNav";
import "../globals.css";

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
    </div>
  );
}
