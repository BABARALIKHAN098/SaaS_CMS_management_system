import type { ReactNode } from "react";

const indicators = { info: "•", success: "✓", warning: "!", danger: "×" };

export function StatusBadge({ tone = "info", children }: { tone?: keyof typeof indicators; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}><span aria-hidden="true">{indicators[tone]}</span>{children}</span>;
}
