import Image from "next/image";

import chuteAlerte from "./chute-alerte.png";
import chute from "./chute.png";

export type FallIconProps = {
  /** Red pictogram of an active alert instead of the black one. */
  alert?: boolean;
  size?: number;
};

/** The fall pictogram. Decorative: the badge or button around it carries the label. */
export function FallIcon({ alert = false, size = 28 }: FallIconProps) {
  return <Image src={alert ? chuteAlerte : chute} alt="" width={size} height={size} unoptimized />;
}
