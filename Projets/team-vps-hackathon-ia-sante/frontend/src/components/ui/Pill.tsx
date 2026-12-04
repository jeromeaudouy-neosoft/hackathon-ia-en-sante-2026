import type { ReactNode } from "react";

export type PillVariant = "neutral" | "primary" | "error";
export type PillSize = "sm" | "lg";

export type PillProps = {
  variant?: PillVariant;
  /** Source Code Pro with tabular figures, for codes such as `ALERT-07`. */
  mono?: boolean;
  size?: PillSize;
  children: ReactNode;
};

const variants: Record<PillVariant, string> = {
  neutral: "bg-surface-container-high text-on-surface-variant",
  primary: "bg-primary text-on-primary",
  error: "bg-error-container text-on-error-container",
};

const sizes: Record<PillSize, string> = {
  sm: "px-gutter-sm py-0.5 text-label-sm",
  lg: "px-gutter-md py-gutter-xs text-headline-md",
};

/** Rounded label: counts on tabs, alert codes on bed cards. */
export function Pill({ variant = "neutral", mono = false, size = "sm", children }: PillProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full ${sizes[size]} ${variants[variant]} ${
        mono ? "font-mono font-bold tabular-nums" : "font-body"
      }`}
    >
      {children}
    </span>
  );
}
