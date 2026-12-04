import type { ReactNode } from "react";

export type HudSurfaceProps = {
  children: ReactNode;
  /** Layout of the content. */
  direction?: "row" | "column";
  /** Accessible name when the surface groups controls (a toolbar). */
  label?: string;
  role?: "toolbar" | "region" | "group";
};

/** Frosted-glass container of the floating controls over the plan (the design's "HUD"). */
export function HudSurface({ children, direction = "row", label, role }: HudSurfaceProps) {
  return (
    <div
      role={role}
      aria-label={label}
      className={`pointer-events-auto flex gap-gutter-sm rounded-lg border border-outline-variant bg-surface-container-lowest/85 p-gutter-sm shadow-sm backdrop-blur-md ${
        direction === "column" ? "flex-col" : "flex-row items-center"
      }`}
    >
      {children}
    </div>
  );
}
