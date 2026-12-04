import { redirect } from "next/navigation";

// Local demonstration: the home page is the list interface (/suivi), which shows the floor
// plan as one of its pages. The plan alone is at /plan.
export default function Home() {
  redirect("/suivi");
}
