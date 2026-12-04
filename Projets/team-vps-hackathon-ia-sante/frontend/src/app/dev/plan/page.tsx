import "@/styles/globals.css";

import { notFound } from "next/navigation";

import { PlanSandbox } from "./PlanSandbox";

// Sandbox of the floor-plan canvas (Track A): fixtures and state toggles. Development only.
export default function PlanSandboxPage() {
  if (process.env.NODE_ENV === "production") notFound();
  return <PlanSandbox />;
}
