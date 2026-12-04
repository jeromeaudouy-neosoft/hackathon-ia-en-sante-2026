"use client";

import type { ReactNode } from "react";
import { Button as AriaButton, type ButtonProps as AriaButtonProps } from "react-aria-components";

export type ButtonVariant = "primary" | "secondary" | "destructive" | "ghost";

export type ButtonProps = Omit<AriaButtonProps, "className" | "style" | "children"> & {
  variant?: ButtonVariant;
  /** Icon shown before the label, such as `<AddIcon />`. */
  icon?: ReactNode;
  children: ReactNode;
};

const variants: Record<ButtonVariant, string> = {
  primary: "bg-primary text-on-primary hover:bg-primary-container",
  secondary: "border border-outline-variant bg-surface-container-lowest text-primary hover:bg-surface-container-low",
  destructive: "bg-error text-on-error hover:bg-on-error-container",
  ghost: "text-primary hover:bg-surface-container",
};

/** Labelled button of the design system (WardWatch "Button"), over React Aria's `Button`. */
export function Button({ variant = "primary", icon, children, ...props }: ButtonProps) {
  return (
    <AriaButton
      {...props}
      className={`inline-flex h-10 items-center justify-center gap-gutter-sm rounded px-gutter-md text-label-lg transition-colors duration-state-change ease-state-change outline-none data-disabled:cursor-not-allowed data-disabled:opacity-40 data-focus-visible:ring-2 data-focus-visible:ring-primary data-focus-visible:ring-offset-2 ${variants[variant]}`}
    >
      {icon ? (
        <span aria-hidden className="text-title-lg leading-none">
          {icon}
        </span>
      ) : null}
      {children}
    </AriaButton>
  );
}
