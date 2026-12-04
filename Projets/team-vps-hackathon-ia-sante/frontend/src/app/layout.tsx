import type { Metadata } from "next";
import { Archivo, Commissioner, Source_Code_Pro } from "next/font/google";

import { AlertBanner } from "@/components/capteur/AlertBanner";

// Fonts of the "WardWatch" design, exposed as CSS variables for src/styles/tokens.css.
// The root layout imports no stylesheet: /suivi and the new pages each bring their own.
const archivo = Archivo({ subsets: ["latin"], variable: "--font-archivo", display: "swap" });
const commissioner = Commissioner({ subsets: ["latin"], variable: "--font-commissioner", display: "swap" });
const sourceCodePro = Source_Code_Pro({ subsets: ["latin"], variable: "--font-source-code-pro", display: "swap" });

export const metadata: Metadata = {
  title: "Veille — Prévention des chutes",
  description: "Prototype de suivi et de prévention du risque de chute.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fr" className={`${archivo.variable} ${commissioner.variable} ${sourceCodePro.variable}`}>
      <body>
        <AlertBanner />
        {children}
      </body>
    </html>
  );
}
