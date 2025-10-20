import Link from "next/link";

const links = [
  { href: "/evals/categorize", label: "Categorization" },
  { href: "/evals/dashboard", label: "Admin Dashboard" },
];

export default function EvalsIndexPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Evaluations</h1>
        <p className="text-sm text-muted-foreground">
          Choose an evaluation workflow below.
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {links.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            className="rounded-xl border bg-card p-6 shadow-sm transition hover:border-primary"
          >
            <h2 className="text-lg font-semibold">{link.label}</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              {link.href.includes("dashboard")
                ? "Admin-only view for live metrics and exports."
                : "Label a subset of emails and help benchmark our models."}
            </p>
          </Link>
        ))}
      </div>
    </div>
  );
}
