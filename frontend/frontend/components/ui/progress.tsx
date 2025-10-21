import * as React from "react";
import { clamp, cn } from "@/lib/utils";

export function Progress({
  value = 0,
  className,
}: {
  value?: number;
  className?: string;
}) {
  const v = clamp(value, 0, 100);
  return (
    <div className={cn("h-2 w-full rounded-full bg-muted", className)}>
      <div
        className="h-2 rounded-full bg-primary transition-all"
        style={{ width: `${v}%` }}
      />
    </div>
  );
}
