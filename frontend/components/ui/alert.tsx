import * as React from "react";
import { cn } from "@/lib/utils";

const tone = {
  info: "bg-sky-50 text-sky-900 border-sky-200 dark:bg-sky-900/20 dark:text-sky-100",
  warn: "bg-amber-50 text-amber-900 border-amber-200 dark:bg-amber-900/20 dark:text-amber-100",
  error:
    "bg-red-50 text-red-900 border-red-200 dark:bg-red-900/20 dark:text-red-100",
  success:
    "bg-emerald-50 text-emerald-900 border-emerald-200 dark:bg-emerald-900/20 dark:text-emerald-100",
};

export function Alert({
  children,
  className,
  variant = "info",
}: React.HTMLAttributes<HTMLDivElement> & { variant?: keyof typeof tone }) {
  return (
    <div
      className={cn("rounded-md border p-3 text-sm", tone[variant], className)}
    >
      {children}
    </div>
  );
}
