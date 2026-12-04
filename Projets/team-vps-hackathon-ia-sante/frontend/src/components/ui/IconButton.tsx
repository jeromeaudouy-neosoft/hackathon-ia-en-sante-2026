"use client";

import type { ReactNode } from "react";
import { Button as AriaButton, type ButtonProps as AriaButtonProps } from "react-aria-components";

export type IconButtonProps = Omit<AriaButtonProps, "className" | "style" | "children" | "aria-label"> & {
  /** Accessible name, required: the button shows no text. */
  label: string;
  icon: ReactNode;
  /** Pressed or active look (the pencil while the edit mode is on). */
  isActive?: boolean;
};

/** Square icon-only button, 40 px, as in the design's HUD. */
export function IconButton({ label, icon, isActive = false, ...props }: IconButtonProps) {
  return (
    <AriaButton
      {...props}
      aria-label={label}
      aria-pressed={isActive}
      className={`inline-flex size-10 items-center justify-center rounded text-headline-md transition-colors duration-state-change ease-state-change outline-none data-disabled:cursor-not-allowed data-disabled:opacity-40 data-focus-visible:ring-2 data-focus-visible:ring-primary ${
        isActive ? "bg-primary text-on-primary" : "text-on-surface-variant hover:bg-surface-container"
      }`}
    >
      <span aria-hidden className="leading-none">
        {icon}
      </span>
    </AriaButton>
  );
}
