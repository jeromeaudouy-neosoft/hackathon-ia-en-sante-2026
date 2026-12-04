import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  turbopack: {
    rules: {
      // Tailwind only processes the new interface's stylesheets; /suivi keeps its plain CSS.
      "**/src/styles/*.css": {
        loaders: ["@tailwindcss/turbopack"],
      },
      // Material Symbols SVGs as React components (src/components/ui/icons.ts).
      "*.svg": {
        loaders: [{ loader: "@svgr/webpack", options: { icon: true, svgProps: { fill: "currentColor" } } }],
        as: "*.js",
      },
    },
  },
};

export default nextConfig;
