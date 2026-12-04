import type { ReactNode } from "react";

export type BadgeVariant = "error" | "warning" | "success" | "neutral";

export type BadgeProps = {
  variant: BadgeVariant;
  icon?: ReactNode;
  /** Text of the badge. Without it the badge is a 44 px circle around the icon. */
  children?: ReactNode;
  /** Accessible name of an icon-only badge (colour is never the only signal). */
  label?: string;
};

const variants: Record<BadgeVariant, string> = {
  error: "border-on-error-container bg-error-container text-on-error-container",
  warning: "border-on-warning-container bg-warning-container text-on-warning-container",
  success: "border-success bg-success-container text-success",
  neutral: "border-outline-variant bg-surface-container text-on-surface-variant",
};

/** Status badge (WardWatch "Badge"): a pill with icon and text, or an icon-only circle. */
export function Badge({ variant, icon, children, label }: BadgeProps) {
  if (children == null) {
    return (
      <span
        role="img"
        aria-label={label}
        className={`inline-flex size-11 shrink-0 items-center justify-center rounded-full border-2 text-headline-lg ${variants[variant]}`}
      >
        {icon}
      </span>
    );
  }
  return (
    <span
      className={`inline-flex items-center gap-gutter-xs rounded-full border px-gutter-sm py-0.5 text-label-sm ${variants[variant]}`}
    >
      {icon ? (
        <span aria-hidden className="text-label-lg leading-none">
          {icon}
        </span>
      ) : null}
      {children}
    </span>
  );
}
