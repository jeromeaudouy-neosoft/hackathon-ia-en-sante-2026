// SVG files are imported as React components through @svgr/webpack (next.config.ts).
declare module "*.svg" {
  import type { FC, SVGProps } from "react";
  const Component: FC<SVGProps<SVGSVGElement>>;
  export default Component;
}
