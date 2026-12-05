import type { ReactNode } from "react";

type BadgeProps = {
  children: ReactNode;
  tone?: "neutral" | "positive" | "attention";
};

const tones = {
  neutral: "bg-ripple-rose text-ripple-charcoal",
  positive: "bg-[#e3eee6] text-[#365743]",
  attention: "bg-ripple-rose text-ripple-red",
};

export function Badge({ children, tone = "neutral" }: BadgeProps) {
  return (
    <span className={`inline-flex rounded-full px-3 py-1 text-xs font-bold ${tones[tone]}`}>
      {children}
    </span>
  );
}
