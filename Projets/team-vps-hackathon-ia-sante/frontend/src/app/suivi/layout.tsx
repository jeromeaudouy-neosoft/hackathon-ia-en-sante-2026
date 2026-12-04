import "../../../styles.css";
import "./next.css";

// The original interface keeps its own global CSS, without Tailwind (D5).
export default function SuiviLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children;
}
