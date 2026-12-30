import type { Metadata } from "next";
import { Inter } from "next/font/google";

import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

/** Global HTML metadata applied across Verdicta pages. */
export const metadata: Metadata = {
  title: {
    default: "Verdicta — Analisis Pasal 54 Ayat (1) KUHP",
    template: "%s | Verdicta",
  },
  description:
    "Sistem pakar analisis ketercerminan keadaan pedoman pemidanaan dalam Pasal 54 ayat (1) KUHP menggunakan AI Extractor dan Forward Chaining.",
};

/**
 * Root App Router layout wrapping every public, auth, user, and admin route.
 */
export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" className={inter.variable}>
      <body className="min-h-screen bg-background text-foreground antialiased">
        {children}
      </body>
    </html>
  );
}