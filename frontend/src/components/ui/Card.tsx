import type { HTMLAttributes } from "react";

export function Card({ className = "", ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={`rounded-3xl border border-ripple-rose bg-white p-6 sm:p-8 ${className}`}
      {...props}
    />
  );
}
